from __future__ import annotations

from dataclasses import dataclass

from texas_poke.equity import EquityResult
from texas_poke.models import GameState


@dataclass
class Decision:
    """行动建议结果。"""

    action: str
    confidence: str
    pot_odds: float
    call_ev: float
    recommended_amount: float
    reasons: list[str]
    warnings: list[str]


def _round_chips(value: float) -> float:
    """统一筹码展示精度。

    训练器可能使用 BB、小盲、大盲或真实筹码；保留两位小数能避免浮点误差
    直接暴露给用户，同时不强行假设最小筹码单位。
    """

    return round(value, 2)


def recommend_action(state: GameState, equity: EquityResult) -> Decision:
    """根据胜率、底池赔率和简单策略规则给出行动建议。

    这是可解释的启发式决策，不是 GTO 求解器；上线产品应在 UI 中提示用户：
    对手范围、位置、弃牌率和历史倾向会显著影响最终动作。
    """

    warnings: list[str] = []
    reasons: list[str] = [
        f"权益 equity 为 {equity.equity:.1%}，来自 {equity.trials} 次{equity.mode}计算。",
    ]

    if state.opponents > 1:
        warnings.append("多人底池下权益实现率会下降，边缘跟注应更谨慎。")
    if state.street == "unknown":
        warnings.append("street 未标注，建议补充翻前/翻牌/转牌/河牌以便细化策略。")

    if state.to_call > 0:
        pot_odds = state.to_call / (state.pot + state.to_call)
        call_ev = equity.equity * (state.pot + state.to_call) - state.to_call
        reasons.append(f"跟注所需胜率为 {pot_odds:.1%}。")
        reasons.append(f"按当前权益估算，跟注 EV 为 {call_ev:.2f}。")

        edge = equity.equity - pot_odds
        if edge < -0.03:
            action = "弃牌"
            confidence = "高"
            amount = 0.0
            reasons.append("权益明显低于底池赔率，继续投入筹码长期期望偏差。")
        elif edge < 0.05:
            action = "跟注"
            confidence = "中"
            amount = _round_chips(state.to_call)
            reasons.append("权益接近或略高于底池赔率，跟注可以接受但不适合扩大底池。")
            warnings.append("如果对手范围偏紧，边缘跟注可能变成负 EV。")
        elif equity.equity >= 0.58:
            action = "加注"
            confidence = "中高"
            base_raise = max(state.min_raise, state.to_call * 3, state.pot * 0.66)
            if state.effective_stack > 0:
                base_raise = min(base_raise, state.effective_stack)
            amount = _round_chips(base_raise)
            reasons.append("权益优势较大，可以通过加注获取价值或保护强牌。")
        else:
            action = "跟注"
            confidence = "中高"
            amount = _round_chips(state.to_call)
            reasons.append("权益高于底池赔率，但尚未达到明显价值加注区间。")

        return Decision(action, confidence, pot_odds, _round_chips(call_ev), amount, reasons, warnings)

    pot_odds = 0.0
    call_ev = 0.0

    if equity.equity >= 0.65:
        action = "下注"
        confidence = "中高"
        amount = _round_chips(max(state.pot * 0.66, state.min_raise))
        reasons.append("无人下注且权益较高，建议下注获取价值。")
    elif equity.equity >= 0.45:
        action = "过牌"
        confidence = "中"
        amount = 0.0
        reasons.append("中等权益适合控池，避免被加注后陷入困难决策。")
    else:
        action = "过牌"
        confidence = "中高"
        amount = 0.0
        reasons.append("当前权益偏低，无需主动扩大底池。")

    return Decision(action, confidence, pot_odds, call_ev, amount, reasons, warnings)
