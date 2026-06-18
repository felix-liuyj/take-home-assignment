from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from libs.report.types import ChartBundle, ProfileBundle

CANVAS_WIDTH = 1280
CANVAS_HEIGHT = 720
BACKGROUND = "#ffffff"
TEXT = "#172033"
MUTED = "#64748b"
BLUE = "#2563eb"
GREEN = "#16a34a"
GRID = "#e2e8f0"


def create_charts(profile: ProfileBundle, output_dir: Path) -> ChartBundle:
    output_dir.mkdir(parents=True, exist_ok=True)
    payment_chart = output_dir / "payment-method-count.png"
    duration_chart = output_dir / "duration-distribution.png"
    _create_horizontal_bar_chart(
        title="支付方式交易笔数分布",
        values=profile.payment_method_counts,
        output_path=payment_chart,
        color=BLUE,
    )
    _create_vertical_bar_chart(
        title="停车时长分布",
        values=profile.duration_bins,
        output_path=duration_chart,
        color=GREEN,
    )
    return ChartBundle(payment_method_chart=payment_chart, duration_chart=duration_chart)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size, index=0)
    return ImageFont.load_default()


def _create_canvas(title: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.text((64, 42), title, fill=TEXT, font=_font(36, bold=True))
    draw.line((64, 96, CANVAS_WIDTH - 64, 96), fill=GRID, width=2)
    return image, draw


def _create_horizontal_bar_chart(title: str, values: dict[str, int], output_path: Path, color: str) -> None:
    image, draw = _create_canvas(title)
    labels = list(values.keys())
    counts = list(values.values())
    max_count = max(counts) if counts else 1
    top = 140
    row_height = 86
    label_width = 180
    chart_left = 260
    chart_right = CANVAS_WIDTH - 150
    for index, (label, count) in enumerate(zip(labels, counts)):
        y = top + index * row_height
        bar_width = int((chart_right - chart_left) * count / max_count)
        draw.text((64, y + 12), label, fill=TEXT, font=_font(25))
        draw.rounded_rectangle((chart_left, y, chart_left + bar_width, y + 38), radius=8, fill=color)
        draw.text((chart_left + bar_width + 14, y + 4), str(count), fill=MUTED, font=_font(23))
    draw.text((64, CANVAS_HEIGHT - 62), "单位：交易笔数", fill=MUTED, font=_font(20))
    image.save(output_path)


def _create_vertical_bar_chart(title: str, values: dict[str, int], output_path: Path, color: str) -> None:
    image, draw = _create_canvas(title)
    labels = list(values.keys())
    counts = list(values.values())
    left = 96
    right = CANVAS_WIDTH - 72
    bottom = CANVAS_HEIGHT - 130
    top = 150
    _draw_vertical_axes(draw, left, top, right, bottom)
    _draw_vertical_bars(draw, labels, counts, color, (left, top, right, bottom))
    draw.text((64, CANVAS_HEIGHT - 62), "单位：交易笔数", fill=MUTED, font=_font(20))
    image.save(output_path)


def _draw_vertical_axes(draw: ImageDraw.ImageDraw, left: int, top: int, right: int, bottom: int) -> None:
    draw.line((left, top, left, bottom), fill=GRID, width=2)
    draw.line((left, bottom, right, bottom), fill=GRID, width=2)


def _draw_vertical_bars(
    draw: ImageDraw.ImageDraw,
    labels: list[str],
    counts: list[int],
    color: str,
    bounds: tuple[int, int, int, int],
) -> None:
    left, top, right, bottom = bounds
    bar_gap = 20
    chart_height = bottom - top
    bar_width = int((right - left - bar_gap * (len(labels) - 1)) / max(len(labels), 1))
    max_count = max(counts) if counts else 1
    for index, (label, count) in enumerate(zip(labels, counts)):
        x = left + index * (bar_width + bar_gap)
        bar_height = int(chart_height * count / max_count)
        y = bottom - bar_height
        draw.rounded_rectangle((x, y, x + bar_width, bottom), radius=7, fill=color)
        draw.text((x + 6, y - 32), str(count), fill=MUTED, font=_font(19))
        _draw_wrapped_label(draw, label, x, bottom + 16, bar_width)


def _draw_wrapped_label(draw: ImageDraw.ImageDraw, label: str, x: int, y: int, width: int) -> None:
    font = _font(17)
    if len(label) <= 5:
        draw.text((x, y), label, fill=TEXT, font=font)
        return
    midpoint = max(1, len(label) // 2)
    draw.text((x, y), label[:midpoint], fill=TEXT, font=font)
    draw.text((x, y + 24), label[midpoint:], fill=TEXT, font=font)
