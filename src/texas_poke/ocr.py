from __future__ import annotations

import json
from pathlib import Path

from texas_poke.models import GameState


class OcrNotConfiguredError(RuntimeError):
    """OCR 未配置或无法从截图提取结构化牌局时抛出。"""


def sidecar_state_path(image_path: str | Path) -> Path:
    """返回截图对应的 JSON 标注文件路径。

    MVP 先使用同名 JSON 作为“识别结果”，这样可以把截图采集、牌局分析和 OCR
    模型训练解耦；后续真正接 OCR 时，只要输出同样结构的 JSON 即可复用决策层。
    """

    image = Path(image_path)
    return image.with_suffix(".json")


def load_state_from_sidecar(image_path: str | Path) -> GameState:
    """从截图同名 JSON 文件读取牌局状态。"""

    path = sidecar_state_path(image_path)
    if not path.exists():
        raise OcrNotConfiguredError(
            f"未找到截图标注文件: {path}。请先创建同名 JSON，或接入授权 OCR 适配器。"
        )
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    return GameState.from_dict(data)


def extract_state_from_image(image_path: str | Path) -> GameState:
    """从截图提取牌局状态。

    当前默认实现只读取同名 JSON 标注文件；这样做的原因是不同牌桌皮肤、字体、
    分辨率和语言会极大影响 OCR 准确率，贸然写死识别规则会让用户误信错误结果。
    """

    return load_state_from_sidecar(image_path)
