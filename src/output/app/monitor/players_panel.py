from interface import theme
from interface.messages import ZH
from interface.ui_text import PLAYER_STATUS, ui
from output.app.monitor.controls import danger_button
from output.app.monitor.rank_panel import CELL_PAD, LEFT, RIGHT, TOP, column_width, column_x
from output.app.painter import Painter

HEADERS = ("players_order", "col_name", "players_number", "status", "")
COLUMNS = len(HEADERS)
KICK_W, KICK_H = 92, 28
ROW_H = 58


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
            paint.text(column_x(index, COLUMNS), y - 12, str(value), 16, theme.TEXT,
                       max_width=column_width(COLUMNS) - CELL_PAD)
        action = f"kick:{player['id']}"
        kick_box = (column_x(len(values), COLUMNS) - KICK_W / 2, y - KICK_H / 2, KICK_W, KICK_H)
        danger_button(paint, kick_box, ("kick", "kick_confirm"), action in armed, action, lang, size=13, radius=6)
        draw_delay(paint, player.get("delay"), y, lang)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)


DELAY_SIZE, DELAY_GAP = 11, 8
SEP_GAP = 4


# 每個數字單獨畫成一小段 帶 tip_<變數名稱> tag 滑鼠移上去會浮出變數名稱 例如 ch1_p67_loss
def draw_line(paint: Painter, line: dict, x: float, y: float) -> None:
    for item in line["items"]:
        if item["sep"]:
            paint.text(x + SEP_GAP, y, item["sep"], DELAY_SIZE, theme.MUTED, anchor="w")
            x += paint.text_width(item["sep"], DELAY_SIZE) + 2 * SEP_GAP
        elif x > LEFT + DELAY_GAP:
            x += DELAY_GAP
        paint.text(x, y, item["text"], DELAY_SIZE, theme.MUTED, anchor="w", tag=f"tip_{item['key']}")
        x += paint.text_width(item["text"], DELAY_SIZE)
    if line["unit"] and line["items"]:
        paint.text(x + SEP_GAP, y, line["unit"], DELAY_SIZE, theme.MUTED, anchor="w")


def draw_delay(paint: Painter, delay: dict | None, y: float, lang: str) -> None:
    left = LEFT + DELAY_GAP
    if delay is None:
        paint.text(left, y + 6, ui("delay_none", lang), DELAY_SIZE, theme.MUTED, anchor="w")
        return
    draw_line(paint, delay["line1"], left, y + 6)
    draw_line(paint, delay["line2"], left, y + 20)
