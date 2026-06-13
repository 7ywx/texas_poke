from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from texas_poke.cards import parse_cards
from texas_poke.decision import recommend_action
from texas_poke.equity import EquityResult
from texas_poke.evaluator import describe_rank, evaluate_best
from texas_poke.models import GameState


class CoreTests(unittest.TestCase):
    def test_evaluate_royal_flush(self) -> None:
        cards = parse_cards(["Ah", "Kh", "Qh", "Jh", "Th", "2c", "3d"])
        self.assertEqual(describe_rank(evaluate_best(cards)), "同花顺")

    def test_duplicate_cards_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            GameState.from_dict(
                {
                    "hero_cards": ["Ah", "Ah"],
                    "board_cards": [],
                    "pot": 10,
                    "to_call": 0,
                    "opponents": 1,
                }
            )

    def test_decision_folds_bad_price(self) -> None:
        state = GameState.from_dict(
            {
                "hero_cards": ["2c", "7d"],
                "board_cards": ["Ah", "Kh", "Qs"],
                "pot": 100,
                "to_call": 100,
                "opponents": 1,
                "street": "flop",
            }
        )
        result = EquityResult(equity=0.2, win_rate=0.2, tie_rate=0.0, loss_rate=0.8, trials=1, mode="test")
        decision = recommend_action(state, result)
        self.assertEqual(decision.action, "弃牌")


if __name__ == "__main__":
    unittest.main()
