from __future__ import annotations

from collections import Counter
from itertools import combinations

from texas_poke.cards import Card


HAND_CATEGORY_NAMES = {
    8: "同花顺",
    7: "四条",
    6: "葫芦",
    5: "同花",
    4: "顺子",
    3: "三条",
    2: "两对",
    1: "一对",
    0: "高牌",
}


def _straight_high(ranks: list[int]) -> int | None:
    """返回顺子的最高张。

    A2345 是德州扑克里唯一 A 当 1 使用的特殊边界；显式加入 1 可以让
    普通的连续窗口逻辑覆盖这个情况，避免后续牌型判断散落特殊分支。
    """

    unique = sorted(set(ranks), reverse=True)
    if 14 in unique:
        unique.append(1)

    for index in range(len(unique) - 4):
        window = unique[index : index + 5]
        if window[0] - window[4] == 4 and len(set(window)) == 5:
            return window[0]
    return None


def evaluate_five(cards: tuple[Card, ...] | list[Card]) -> tuple[int, tuple[int, ...]]:
    """评估 5 张牌牌力。

    返回值第一位是牌型等级，第二位是比较踢脚牌的序列；Python 元组天然支持
    字典序比较，因此更高牌力可以直接用 max 选出。
    """

    if len(cards) != 5:
        raise ValueError("evaluate_five 只能评估 5 张牌")

    ranks = sorted((card.rank for card in cards), reverse=True)
    suits = [card.suit for card in cards]
    counts = Counter(ranks)
    by_count_then_rank = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)
    flush = len(set(suits)) == 1
    straight = _straight_high(ranks)

    if flush and straight is not None:
        return 8, (straight,)

    if by_count_then_rank[0][1] == 4:
        four_rank = by_count_then_rank[0][0]
        kicker = max(rank for rank in ranks if rank != four_rank)
        return 7, (four_rank, kicker)

    if by_count_then_rank[0][1] == 3 and by_count_then_rank[1][1] == 2:
        return 6, (by_count_then_rank[0][0], by_count_then_rank[1][0])

    if flush:
        return 5, tuple(ranks)

    if straight is not None:
        return 4, (straight,)

    if by_count_then_rank[0][1] == 3:
        trips = by_count_then_rank[0][0]
        kickers = sorted((rank for rank in ranks if rank != trips), reverse=True)
        return 3, (trips, *kickers)

    pair_ranks = sorted((rank for rank, count in counts.items() if count == 2), reverse=True)
    if len(pair_ranks) == 2:
        kicker = max(rank for rank in ranks if rank not in pair_ranks)
        return 2, (pair_ranks[0], pair_ranks[1], kicker)

    if len(pair_ranks) == 1:
        pair = pair_ranks[0]
        kickers = sorted((rank for rank in ranks if rank != pair), reverse=True)
        return 1, (pair, *kickers)

    return 0, tuple(ranks)


def evaluate_best(cards: list[Card]) -> tuple[int, tuple[int, ...]]:
    """从 5-7 张牌中选出最佳 5 张牌。

    当前工具面向训练和复盘，清晰可靠比过早优化更重要；7 选 5 只有 21 种组合，
    枚举全部组合足够快，也便于测试和排错。
    """

    if len(cards) < 5 or len(cards) > 7:
        raise ValueError("德州扑克评估需要 5 到 7 张牌")
    return max(evaluate_five(tuple(combo)) for combo in combinations(cards, 5))


def describe_rank(score: tuple[int, tuple[int, ...]]) -> str:
    """把牌力等级转成人可读文案。"""

    return HAND_CATEGORY_NAMES[score[0]]
