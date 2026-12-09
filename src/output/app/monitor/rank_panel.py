from interface import theme
from interface.ui_text import DEFAULT_LANG, STATUS, ui
from output.app.painter import Painter

LEFT, RIGHT, TOP, ROW_H = 28, 554, 236, 40
HEADERS = ("m_rank_order", "m_rank_number", "m_rank_guesses", "m_rank_status")


def column_x(index: int) -> float:
    step = (RIGHT - LEFT) / len(HEADERS)
    return LEFT + step * (index + 0.5)


def row_color(player: dict) -> str:
    if player["order"]:
        return theme.ACCENT
    return theme.MUTED if player["status"] == "left" else theme.TEXT


def draw_rank(paint: Painter, data: dict, lang: str = DEFAULT_LANG) -> None:
    for index, header in enumerate(HEADERS):
        paint.text(column_x(index), TOP, ui(header, lang), 13, theme.MUTED)
    paint.line(LEFT, TOP + 18, RIGHT, theme.LINE)
    if not data["rank"]:
        paint.text((LEFT + RIGHT) / 2, TOP + 70, ui("m_rank_empty", lang), 15, theme.MUTED)
        return
    for row, player in enumerate(data["rank"]):
        y = TOP + 44 + row * ROW_H
        values = (player["order"] or "—", ui("player_chip", lang, number=player["number"]), player["guesses"],
                  STATUS[lang][player["status"]])
        for index, value in enumerate(values):
            paint.text(column_x(index), y, str(value), 16, row_color(player))
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)
