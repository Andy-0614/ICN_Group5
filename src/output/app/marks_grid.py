from game.note_marks import DIGITS, MARK_MAYBE, MARK_NOT
from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter
from output.app.raster import stroke_image

LABEL_W, GAP = 44, 3


def cell_size(width: float, length: int, max_height: float) -> int:
    by_width = (width - LABEL_W) / len(DIGITS) - GAP
    by_height = max_height / length - GAP
    return int(min(34, by_width, by_height))


def draw_marks(paint: Painter, left: float, top: float, width: float, max_height: float,
               marks: list[list[int]], lang: str = ZH) -> float:
    size = cell_size(width, len(marks), max_height)
    step = size + GAP
    grid_left = left + (width - LABEL_W - step * len(DIGITS)) / 2 + LABEL_W
    for position, row in enumerate(marks):
        y = top + position * step
        paint.text(grid_left - 8, y + size / 2, ui("position", lang, n=position + 1), 13, theme.MUTED, anchor="e")
        for digit_index, mark in enumerate(row):
            draw_cell(paint, grid_left + digit_index * step, y, size, DIGITS[digit_index], mark,
                      f"mark:{position}:{digit_index}")
    return top + len(marks) * step


MARK_COLORS = {MARK_MAYBE: theme.MAYBE, MARK_NOT: theme.EXCLUDED}


STROKES = {MARK_MAYBE: (0.2, 0.55, 0.42, 0.78, 0.82, 0.24), MARK_NOT: (0.2, 0.8, 0.8, 0.2)}


def draw_cell(paint: Painter, x: float, y: float, size: int, digit: str, mark: int, action: str) -> None:
    tag = paint.new_tag()
    color = MARK_COLORS.get(mark, theme.MUTED)
    paint.rect(x, y, size, size, theme.PANEL, tag, radius=6)
    paint.text(x + size / 2, y + size / 2, digit, max(10, size // 2), color, bold=mark in MARK_COLORS, tag=tag)
    if mark in MARK_COLORS:
        paint.image(x, y, ("stroke", mark, size, color), lambda: stroke_image(STROKES[mark], size, 2, color),
                    anchor="nw", tag=tag)
    paint.bind(tag, action)
