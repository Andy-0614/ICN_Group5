from interface import theme
from interface.messages import ZH
from interface.ui_text import PLAYER_STATUS, ui
from output.app.monitor.controls import ARMED_TEXT
from output.app.monitor.rank_panel import CELL_PAD, LEFT, RIGHT, ROW_H, TOP, column_width, column_x
from output.app.painter import Painter

HEADERS = ("players_order", "col_name", "players_number", "status", "")
COLUMNS = len(HEADERS)
KICK_W, KICK_H = 92, 28


def draw_players(paint: Painter, data: dict, armed: frozenset[str], lang: str = ZH) -> None:
    for index, header in enumerate(HEADERS):
        paint.text(column_x(index, COLUMNS), TOP, ui(header, lang) if header else "", 13, theme.MUTED)
    paint.line(LEFT, TOP + 18, RIGHT, theme.LINE)
    if not data["players"]:
        paint.text((LEFT + RIGHT) / 2, TOP + 70, ui("players_empty", lang), 15, theme.MUTED)
        return
    for row, player in enumerate(data["players"]):
        y = TOP + 44 + row * ROW_H
        number = ui("number_short", lang, number=player["number"]) if player["number"] else "—"
        values = (row + 1, player["name"] or "—", number, PLAYER_STATUS[lang][player["status"]])
        for index, value in enumerate(values):
            paint.text(column_x(index, COLUMNS), y, str(value), 16, theme.TEXT,
                       max_width=column_width(COLUMNS) - CELL_PAD)
        draw_kick(paint, column_x(len(values), COLUMNS), y, player["id"], armed, lang)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)


def draw_kick(paint: Painter, x: float, y: float, player: str, armed: frozenset[str], lang: str = ZH) -> None:
    action = f"kick:{player}"
    is_armed = action in armed
    tag = paint.new_tag()
    paint.rect(x - KICK_W / 2, y - KICK_H / 2, KICK_W, KICK_H, theme.ERROR if is_armed else theme.PANEL, tag, radius=6)
    paint.text(x, y, ui("kick_confirm" if is_armed else "kick", lang), 13, ARMED_TEXT if is_armed else theme.ERROR,
               bold=True, tag=tag)
    paint.bind(tag, action)
