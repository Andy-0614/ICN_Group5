from interface import theme
from interface.messages import ZH
from interface.ui_text import PLAYER_STATUS, ui
from output.app.monitor.controls import danger_button
from output.app.monitor.rank_panel import CELL_PAD, LEFT, RIGHT, TOP, column_width, column_x
from output.app.painter import Painter

STATUS_COLUMN = 3
HEADERS = ("players_order", "col_name", "players_number", "status", "")
COLUMNS = len(HEADERS)
KICK_W, KICK_H = 92, 28
ROW_H = 50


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
            paint.text(column_x(index, COLUMNS), y - (9 if index == STATUS_COLUMN and player.get("delay") else 0), str(value), 16, theme.TEXT,
                       max_width=column_width(COLUMNS) - CELL_PAD)
        action = f"kick:{player['id']}"
        kick_box = (column_x(len(values), COLUMNS) - KICK_W / 2, y - KICK_H / 2, KICK_W, KICK_H)
        danger_button(paint, kick_box, ("kick", "kick_confirm"), action in armed, action, lang, size=13, radius=6)
        draw_delay(paint, player.get("delay"), column_x(STATUS_COLUMN, COLUMNS), y + 11)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)


DELAY_SIZE, ITEM_GAP = 11, 10


# 延遲與掉封包畫在狀態文字下面 置中 帶 tip_<變數名稱> tag 滑鼠移上去浮出「變數名稱 = 值」與其他數字
def draw_delay(paint: Painter, delay: dict | None, center_x: float, y: float) -> None:
    if not delay or not delay["items"]:
        return
    widths = [paint.text_width(item["text"], DELAY_SIZE) for item in delay["items"]]
    x = center_x - (sum(widths) + ITEM_GAP * (len(widths) - 1)) / 2
    for item, width in zip(delay["items"], widths):
        paint.tips[item["key"]] = item["tip"]
        paint.text(x, y, item["text"], DELAY_SIZE, theme.TEXT if item["strong"] else theme.MUTED, anchor="w",
                   bold=item["strong"], tag=f"tip_{item['key']}")
        x += width + ITEM_GAP
