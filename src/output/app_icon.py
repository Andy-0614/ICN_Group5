import base64
import io
from functools import lru_cache

from PIL import Image

from interface import theme
from output.app.raster import rounded_rect, text_image

TILES = (("1", theme.BOX), ("A", theme.ACCENT), ("2", theme.BOX), ("B", theme.ACCENT))
GRID = 2
GAP_RATIO, RADIUS_RATIO, TEXT_RATIO = 0.08, 0.24, 0.6
APP_SIZES = (16, 32, 48, 64, 256)
FAVICON_SIZE = 64


@lru_cache
def app_icon(size: int) -> Image.Image:
    gap = max(1, round(size * GAP_RATIO))
    tile = (size - gap) // GRID
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for index, (char, color) in enumerate(TILES):
        left = (index % GRID) * (tile + gap)
        top = (index // GRID) * (tile + gap)
        image.alpha_composite(rounded_rect(tile, tile, max(1, round(tile * RADIUS_RATIO)), color), (left, top))
        glyph = text_image(char, max(1, round(tile * TEXT_RATIO)), theme.BOX_TEXT, bold=True)
        image.alpha_composite(glyph, (left + (tile - glyph.width) // 2, top + (tile - glyph.height) // 2))
    return image


@lru_cache
def favicon_data_uri() -> str:
    buffer = io.BytesIO()
    app_icon(FAVICON_SIZE).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
