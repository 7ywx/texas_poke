from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from texas_poke.cards import Card, parse_cards


@dataclass
class GameState:
    """一次决策所需的牌局状态。

    这个模型是截图识别、手动输入、历史手牌导入和自研牌桌 API 之间的稳定契约；
    后续无论 OCR 怎么改，都应该先转换成这个结构再进入概率和决策引擎。
    """

    hero_cards: list[Card]
    board_cards: list[Card]
    pot: float
    to_call: float
    opponents: int
    street: str = "unknown"
    position: str = "unknown"
    effective_stack: float = 0.0
    min_raise: float = 0.0
    notes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GameState":
        hero_cards = parse_cards(data.get("hero_cards", []))
        board_cards = parse_cards(data.get("board_cards", []))

        if len(hero_cards) != 2:
            raise ValueError("hero_cards 必须正好包含 2 张手牌")
        if len(board_cards) > 5:
            raise ValueError("board_cards 最多包含 5 张公共牌")
        if len(set(hero_cards + board_cards)) != len(hero_cards + board_cards):
            raise ValueError("手牌和公共牌存在重复")

        opponents = int(data.get("opponents", 1))
        if opponents < 1:
            raise ValueError("opponents 至少为 1")

        pot = float(data.get("pot", 0))
        to_call = float(data.get("to_call", 0))
        if pot < 0 or to_call < 0:
            raise ValueError("pot 和 to_call 不能为负数")

        return cls(
            hero_cards=hero_cards,
            board_cards=board_cards,
            pot=pot,
            to_call=to_call,
            opponents=opponents,
            street=str(data.get("street", "unknown")),
            position=str(data.get("position", "unknown")),
            effective_stack=float(data.get("effective_stack", 0)),
            min_raise=float(data.get("min_raise", 0)),
            notes=[str(item) for item in data.get("notes", [])],
        )

    def known_cards(self) -> list[Card]:
        return [*self.hero_cards, *self.board_cards]

    def board_cards_needed(self) -> int:
        return 5 - len(self.board_cards)
