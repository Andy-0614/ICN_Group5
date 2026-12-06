from functools import lru_cache

from output.app.raster import glyph_height
from output.app.svg_icons import render as render_icon

REFERENCE_SIZE = 240
INK_COLOR = "#000000"


@lru_cache
def ink_ratio(icon: str) -> float:
    left, top, right, bottom = render_icon(icon, REFERENCE_SIZE, INK_COLOR).getbbox()
    return (bottom - top) / REFERENCE_SIZE


def icon_size_for_text(icon: str, text_size: int, bold: bool = True) -> int:
    return round(glyph_height(bold, text_size) / ink_ratio(icon))


def icon_em_for_text(icon: str, bold: bool = True) -> float:
    return round(icon_size_for_text(icon, REFERENCE_SIZE, bold) / REFERENCE_SIZE, 3)
