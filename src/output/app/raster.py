import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from interface.theme import FONT_FILE, FONT_WEIGHT

SUPERSAMPLE = 4
CJK_SAMPLE = "國"
EXTENT_SAMPLE = "國Agjy0"
LINE_SPACING = 1.4


@lru_cache
def font(bold: bool, size: int) -> ImageFont.FreeTypeFont:
    loaded = ImageFont.truetype(str(FONT_FILE), size)
    loaded.set_variation_by_axes([FONT_WEIGHT[bold]])
    return loaded


@lru_cache(maxsize=1024)
def text_image(text: str, size: int, color: str, bold: bool = False, align: str = "center") -> Image.Image:
    text_font = font(bold, size)
    center, half = visual_center(bold, size)
    step = round(size * LINE_SPACING)
    lines = text.split("\n")
    widths = [math.ceil(text_font.getlength(line)) for line in lines]
    width = max(1, *widths)
    image = Image.new("RGBA", (width, 2 * half + step * (len(lines) - 1)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for index, (line, line_width) in enumerate(zip(lines, widths)):
        x = {"left": 0, "right": width - line_width}.get(align, (width - line_width) / 2)
        draw.text((x, half - center + index * step), line, font=text_font, fill=color, anchor="ls")
    return image


@lru_cache
def glyph_height(bold: bool, size: int) -> int:
    _, top, _, bottom = font(bold, size).getbbox(CJK_SAMPLE, anchor="ls")
    return bottom - top


@lru_cache
def visual_center(bold: bool, size: int) -> tuple[float, int]:
    text_font = font(bold, size)
    _, cjk_top, _, cjk_bottom = text_font.getbbox(CJK_SAMPLE, anchor="ls")
    _, top, _, bottom = text_font.getbbox(EXTENT_SAMPLE, anchor="ls")
    center = (cjk_top + cjk_bottom) / 2
    return center, math.ceil(max(center - top, bottom - center))


@lru_cache(maxsize=64)
def rounded_rect(width: int, height: int, radius: int, color: str) -> Image.Image:
    big = Image.new("RGBA", (width * SUPERSAMPLE, height * SUPERSAMPLE), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1),
                                          radius=radius * SUPERSAMPLE, fill=color)
    return big.resize((width, height), Image.LANCZOS)


@lru_cache(maxsize=64)
def stroke_image(points: tuple[float, ...], size: int, width: int, color: str) -> Image.Image:
    big = Image.new("RGBA", (size * SUPERSAMPLE, size * SUPERSAMPLE), (0, 0, 0, 0))
    scaled = [value * size * SUPERSAMPLE for value in points]
    ImageDraw.Draw(big).line(scaled, fill=color, width=width * SUPERSAMPLE, joint="curve")
    radius = width * SUPERSAMPLE / 2
    for x, y in (scaled[:2], scaled[-2:]):
        ImageDraw.Draw(big).ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    return big.resize((size, size), Image.LANCZOS)
