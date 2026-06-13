from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import combinations
from math import comb

from texas_poke.cards import Card, remaining_deck
from texas_poke.evaluator import evaluate_best
from texas_poke.models import GameState


@dataclass
class EquityResult:
    """胜率模拟结果。

    equity 是最终决策用的权益值，平分底池时按实际分成计算；win/tie/loss
    保留事件比例，方便复盘时解释“为什么 equity 和胜率不完全一样”。
    """

    equity: float
    win_rate: float
    tie_rate: float
    loss_rate: float
    trials: int
    mode: str


def _deal_random_opponents(deck: list[Card], opponents: int, rng: random.Random) -> tuple[list[list[Card]], list[Card]]:
    """随机给对手发牌并返回剩余牌库。

    每个对手两张牌必须从同一个剩余牌库连续抽取，不能对每个对手重新采样；
    否则会出现不同玩家拿到同一张牌的非法局面。
    """

    shuffled = deck[:]
    rng.shuffle(shuffled)
    opponent_cards = []
    cursor = 0
    for _ in range(opponents):
        opponent_cards.append(shuffled[cursor : cursor + 2])
        cursor += 2
    return opponent_cards, shuffled[cursor:]


def _score_trial(hero_cards: list[Card], board_cards: list[Card], opponent_cards: list[list[Card]]) -> tuple[float, str]:
    """计算单次试验的收益份额。

    返回 1 表示独赢，0 表示输，平分时返回 1 / 并列赢家数量；这个份额直接
    对应长期底池权益，比只记录胜负更适合下注 EV 计算。
    """

    hero_score = evaluate_best([*hero_cards, *board_cards])
    opponent_scores = [evaluate_best([*cards, *board_cards]) for cards in opponent_cards]
    best_score = max([hero_score, *opponent_scores])

    if hero_score < best_score:
        return 0.0, "loss"

    winners = 1 + sum(1 for score in opponent_scores if score == best_score)
    if winners == 1:
        return 1.0, "win"
    return 1.0 / winners, "tie"


def simulate_equity(state: GameState, iterations: int = 20000, seed: int | None = None) -> EquityResult:
    """用 Monte Carlo 随机模拟估算胜率。

    多人底池和未知对手范围的组合量会快速膨胀，随机模拟是 MVP 阶段最稳妥的
    折中；iterations 越高结果越稳定，但 UI 响应会变慢。
    """

    if iterations <= 0:
        raise ValueError("iterations 必须大于 0")

    rng = random.Random(seed)
    deck = remaining_deck(state.known_cards())
    needed_board = state.board_cards_needed()
    need_cards = state.opponents * 2 + needed_board
    if len(deck) < need_cards:
        raise ValueError("剩余牌库不足，牌局状态不合法")

    equity_total = 0.0
    wins = 0
    ties = 0
    losses = 0

    for _ in range(iterations):
        opponents, rest = _deal_random_opponents(deck, state.opponents, rng)
        completed_board = [*state.board_cards, *rest[:needed_board]]
        share, outcome = _score_trial(state.hero_cards, completed_board, opponents)

        equity_total += share
        if outcome == "win":
            wins += 1
        elif outcome == "tie":
            ties += 1
        else:
            losses += 1

    return EquityResult(
        equity=equity_total / iterations,
        win_rate=wins / iterations,
        tie_rate=ties / iterations,
        loss_rate=losses / iterations,
        trials=iterations,
        mode="monte_carlo",
    )


def exact_heads_up_equity(state: GameState, max_trials: int = 300000) -> EquityResult | None:
    """单挑场景下尝试精确枚举。

    公共牌未知较多时组合数可能很大；超过 max_trials 就返回 None，让调用方
    回退到 Monte Carlo，避免命令行或前端长时间无响应。
    """

    if state.opponents != 1:
        return None

    deck = remaining_deck(state.known_cards())
    needed_board = state.board_cards_needed()

    # 先估算组合量再进入枚举，避免翻前/翻牌这类巨大状态在循环中跑很久才回退。
    # 对手先拿 2 张后，补齐公共牌只会从剩余牌库中选择 needed_board 张。
    estimated_trials = comb(len(deck), 2) * comb(len(deck) - 2, needed_board)
    if estimated_trials > max_trials:
        return None

    opponent_combos = list(combinations(deck, 2))

    total_trials = 0
    equity_total = 0.0
    wins = 0
    ties = 0
    losses = 0

    for opponent_combo in opponent_combos:
        used = set(opponent_combo)
        board_deck = [card for card in deck if card not in used]
        board_combos = combinations(board_deck, needed_board) if needed_board else [()]

        for board_combo in board_combos:
            total_trials += 1
            if total_trials > max_trials:
                return None

            board = [*state.board_cards, *board_combo]
            share, outcome = _score_trial(state.hero_cards, board, [list(opponent_combo)])
            equity_total += share

            if outcome == "win":
                wins += 1
            elif outcome == "tie":
                ties += 1
            else:
                losses += 1

    if total_trials == 0:
        raise ValueError("没有可枚举的牌局组合")

    return EquityResult(
        equity=equity_total / total_trials,
        win_rate=wins / total_trials,
        tie_rate=ties / total_trials,
        loss_rate=losses / total_trials,
        trials=total_trials,
        mode="exact_heads_up",
    )
