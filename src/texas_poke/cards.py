from __future__ import annotations

from dataclasses import dataclass


RANK_TO_VALUE = {
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "T": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
    "A": 14,
}

VALUE_TO_RANK = {value: rank for rank, value in RANK_TO_VALUE.items()}

SUITS = {"c", "d", "h", "s"}


@dataclass(frozen=True, order=True)
class Card:
    """单张牌。

    rank 使用 2-14 的数值，是为了让牌力比较可以直接使用元组排序；
    suit 使用 c/d/h/s，避免在核心计算里混入界面文案，后续接 OCR 或 UI 时也更稳定。
    """

    rank: int
    suit: str

    def __post_init__(self) -> None:
        if self.rank not in VALUE_TO_RANK:
            raise ValueError(f"非法点数: {self.rank}")
        if self.suit not in SUITS:
            raise ValueError(f"非法花色: {self.suit}")

    def __str__(self) -> str:
        return f"{VALUE_TO_RANK[self.rank]}{self.suit}"


def parse_card(text: str) -> Card:
    """解析单张牌。

    支持 As、TD、10h 这类常见写法；统一转成内部格式可以降低 OCR、
    手动输入和测试样例之间的兼容风险。
    """

    token = text.strip()
    if len(token) < 2:
        raise ValueError(f"牌面过短: {text!r}")

    suit = token[-1].lower()
    rank_text = token[:-1].upper()
    if rank_text == "10":
        rank_text = "T"

    if rank_text not in RANK_TO_VALUE:
        raise ValueError(f"非法点数: {text!r}")
    if suit not in SUITS:
        raise ValueError(f"非法花色: {text!r}")
    return Card(RANK_TO_VALUE[rank_text], suit)


def parse_cards(values: list[str] | tuple[str, ...]) -> list[Card]:
    """解析多张牌并检查重复牌。

    重复牌通常代表 OCR 或人工录入出错，必须尽早失败；否则胜率模拟会在
    缺牌的牌库上运行，结果会产生系统性偏差。
    """

    cards = [parse_card(value) for value in values]
    if len(set(cards)) != len(cards):
        repeated = ", ".join(str(card) for card in cards)
        raise ValueError(f"存在重复牌: {repeated}")
    return cards


def full_deck() -> list[Card]:
    """生成标准 52 张牌牌库。"""

    return [Card(rank, suit) for rank in RANK_TO_VALUE.values() for suit in sorted(SUITS)]


def remaining_deck(known_cards: list[Card]) -> list[Card]:
    """从完整牌库移除已知牌。

    这里不静默处理重复牌，因为重复牌代表上游状态不可信，继续计算会让
    决策建议看似正常但实际错误。
    """

    if len(set(known_cards)) != len(known_cards):
        raise ValueError("已知牌中存在重复牌")
    known = set(known_cards)
    return [card for card in full_deck() if card not in known]
