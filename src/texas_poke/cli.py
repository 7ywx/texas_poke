from __future__ import annotations

import argparse
import json
from pathlib import Path

from texas_poke.decision import recommend_action
from texas_poke.equity import exact_heads_up_equity, simulate_equity
from texas_poke.models import GameState
from texas_poke.ocr import extract_state_from_image
from texas_poke.screenshot import capture_screenshot, parse_region


def _load_state(path: str | Path) -> GameState:
    with Path(path).open("r", encoding="utf-8") as file:
        return GameState.from_dict(json.load(file))


def _calculate(state: GameState, iterations: int, seed: int | None):
    """优先使用可承受的精确枚举，否则回退到 Monte Carlo。

    精确枚举在单挑和公共牌较多时能给出无抽样误差的结果；公共牌较少时组合量过大，
    回退随机模拟能保证命令行快速返回。
    """

    exact = exact_heads_up_equity(state)
    if exact is not None:
        return exact
    return simulate_equity(state, iterations=iterations, seed=seed)


def _format_percent(value: float) -> str:
    return f"{value:.2%}"


def print_report(state: GameState, iterations: int, seed: int | None, as_json: bool) -> None:
    equity = _calculate(state, iterations=iterations, seed=seed)
    decision = recommend_action(state, equity)

    if as_json:
        payload = {
            "equity": equity.equity,
            "win_rate": equity.win_rate,
            "tie_rate": equity.tie_rate,
            "loss_rate": equity.loss_rate,
            "trials": equity.trials,
            "mode": equity.mode,
            "action": decision.action,
            "confidence": decision.confidence,
            "pot_odds": decision.pot_odds,
            "call_ev": decision.call_ev,
            "recommended_amount": decision.recommended_amount,
            "reasons": decision.reasons,
            "warnings": decision.warnings,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    print("德州扑克决策报告")
    print("================")
    print(f"手牌: {' '.join(str(card) for card in state.hero_cards)}")
    print(f"公共牌: {' '.join(str(card) for card in state.board_cards) or '无'}")
    print(f"街道: {state.street}")
    print(f"位置: {state.position}")
    print(f"对手数: {state.opponents}")
    print(f"底池: {state.pot}")
    print(f"需跟注: {state.to_call}")
    print("")
    print(f"权益 equity: {_format_percent(equity.equity)}")
    print(f"胜率: {_format_percent(equity.win_rate)}")
    print(f"平局率: {_format_percent(equity.tie_rate)}")
    print(f"失败率: {_format_percent(equity.loss_rate)}")
    print(f"计算模式: {equity.mode}，样本/枚举次数: {equity.trials}")
    print("")
    print(f"推荐动作: {decision.action}")
    print(f"置信度: {decision.confidence}")
    print(f"建议金额: {decision.recommended_amount}")
    print(f"底池赔率: {_format_percent(decision.pot_odds)}")
    print(f"跟注 EV: {decision.call_ev}")
    print("")
    print("理由:")
    for reason in decision.reasons:
        print(f"- {reason}")
    if decision.warnings:
        print("")
        print("注意:")
        for warning in decision.warnings:
            print(f"- {warning}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="德州扑克截图复盘和概率决策辅助工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="分析结构化 JSON 牌局")
    analyze.add_argument("--state", required=True, help="牌局 JSON 文件路径")
    analyze.add_argument("--iterations", type=int, default=20000, help="Monte Carlo 模拟次数")
    analyze.add_argument("--seed", type=int, default=None, help="随机种子，便于复现实验")
    analyze.add_argument("--json", action="store_true", help="输出 JSON 报告")

    capture = subparsers.add_parser("capture", help="在授权场景保存屏幕截图")
    capture.add_argument("--output", required=True, help="截图输出路径")
    capture.add_argument("--region", default=None, help="截图区域，格式 x,y,w,h")

    analyze_image = subparsers.add_parser("analyze-screenshot", help="分析截图及同名 JSON 标注")
    analyze_image.add_argument("--image", required=True, help="截图路径")
    analyze_image.add_argument("--iterations", type=int, default=20000, help="Monte Carlo 模拟次数")
    analyze_image.add_argument("--seed", type=int, default=None, help="随机种子，便于复现实验")
    analyze_image.add_argument("--json", action="store_true", help="输出 JSON 报告")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "capture":
        region = parse_region(args.region)
        output = capture_screenshot(args.output, region=region)
        print(f"截图已保存: {output}")
        return

    if args.command == "analyze":
        state = _load_state(args.state)
        print_report(state, iterations=args.iterations, seed=args.seed, as_json=args.json)
        return

    if args.command == "analyze-screenshot":
        state = extract_state_from_image(args.image)
        print_report(state, iterations=args.iterations, seed=args.seed, as_json=args.json)
        return

    parser.error(f"未知命令: {args.command}")


if __name__ == "__main__":
    main()
