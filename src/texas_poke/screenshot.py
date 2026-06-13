from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CaptureRegion:
    """截图区域，单位为屏幕像素。"""

    left: int
    top: int
    width: int
    height: int


def parse_region(text: str | None) -> CaptureRegion | None:
    """解析 x,y,w,h 格式的截图区域。

    区域截图能减少 OCR 噪声，也能避免把授权牌桌以外的隐私内容写入图片；
    所以命令行保留这个参数，并在 README 中建议优先使用。
    """

    if not text:
        return None
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 4:
        raise ValueError("region 必须是 x,y,w,h 格式")
    left, top, width, height = [int(part) for part in parts]
    if width <= 0 or height <= 0:
        raise ValueError("region 的宽高必须大于 0")
    return CaptureRegion(left, top, width, height)


def capture_screenshot(output_path: str | Path, region: CaptureRegion | None = None) -> Path:
    """保存屏幕截图。

    Pillow 和 mss 都是可选依赖，是为了让概率分析核心在没有图像库时仍可运行；
    自动截图只应在自研牌桌、授权测试环境或离线复盘素材中使用。
    """

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import ImageGrab
    except ImportError as exc:
        raise RuntimeError("截图功能需要安装可选依赖: pip install .[screenshot]") from exc

    bbox = None
    if region is not None:
        bbox = (region.left, region.top, region.left + region.width, region.top + region.height)

    image = ImageGrab.grab(bbox=bbox)
    image.save(output)
    return output
