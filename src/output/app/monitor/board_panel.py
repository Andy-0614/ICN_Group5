from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.monitor.controls import ARMED_TEXT
from output.app.monitor.rank_panel import CELL_PAD, LEFT, RIGHT, ROW_H, TOP, column_width, column_x
from output.app.painter import Painter

HEADERS = ("board_place", "col_name", "board_solved_col", "board_played_col", "board_average_col", "board_best_col")
COLUMNS = len(HEADERS)
APP_ROWS = 8
CLEAR_W, CLEAR_H, CLEAR_GAP = 140, 30, 10


# 累積排行 視窗放得下前 8 名 下面是清除按鈕
def draw_board(paint: Painter, data: dict, armed: frozenset[str], lang: str = ZH) -> None:
    for index, header in enumerate(HEADERS):
        paint.text(column_x(index, COLUMNS), TOP, ui(header, lang), 13, theme.MUTED)
    paint.line(LEFT, TOP + 18, RIGHT, theme.LINE)
    rows = data["leaderboard"][:APP_ROWS]
    if not rows:
        paint.text((LEFT + RIGHT) / 2, TOP + 70, ui("board_empty", lang), 15, theme.MUTED)
        return
    for row, score in enumerate(rows):
        y = TOP + 44 + row * ROW_H
        values = (score["place"], score["name"], score["solved"], score["played"],
                  score["average"] if score["solved"] else "—", score["best"] or "—")
        for index, value in enumerate(values):
            paint.text(column_x(index, COLUMNS), y, str(value), 16, theme.ACCENT if row == 0 else theme.TEXT,
                       max_width=column_width(COLUMNS) - CELL_PAD)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)
    draw_clear(paint, TOP + 44 + APP_ROWS * ROW_H - ROW_H / 2 + CLEAR_GAP, "clear" in armed, lang)


def draw_clear(paint: Painter, top: float, armed: bool, lang: str = ZH) -> None:
    tag = paint.new_tag()
    left = RIGHT - CLEAR_W
    paint.rect(left, top, CLEAR_W, CLEAR_H, theme.ERROR if armed else theme.PANEL, tag, radius=6)
    paint.text(left + CLEAR_W / 2, top + CLEAR_H / 2, ui("board_clear_confirm" if armed else "board_clear", lang), 13,
               ARMED_TEXT if armed else theme.ERROR, bold=True, tag=tag)
    paint.bind(tag, "clear")
