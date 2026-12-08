from interface import theme
from interface.i18n_zh import PLAYER_STATUS
from output.app.monitor.controls import ARMED_TEXT
from output.app.monitor.rank_panel import CELL_PAD, LEFT, RIGHT, ROW_H, TOP, column_width, column_x
from output.app.painter import Painter

HEADERS = ("連線順序", "名字", "本局編號", "狀態", "")
COLUMNS = len(HEADERS)
KICK_W, KICK_H = 92, 28


def draw_players(paint: Painter, data: dict, armed: frozenset[str]) -> None:
    for index, header in enumerate(HEADERS):
        paint.text(column_x(index, COLUMNS), TOP, header, 13, theme.MUTED)
    paint.line(LEFT, TOP + 18, RIGHT, theme.LINE)
    if not data["players"]:
        paint.text((LEFT + RIGHT) / 2, TOP + 70, "目前沒有玩家連線", 15, theme.MUTED)
        return
    for row, player in enumerate(data["players"]):
        y = TOP + 44 + row * ROW_H
        values = (row + 1, player["name"] or "—", f"{player['number']} 號" if player["number"] else "—",
                  PLAYER_STATUS[player["status"]])
        for index, value in enumerate(values):
            paint.text(column_x(index, COLUMNS), y, str(value), 16, theme.TEXT,
                       max_width=column_width(COLUMNS) - CELL_PAD)
        draw_kick(paint, column_x(len(values), COLUMNS), y, player["id"], armed)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)


def draw_kick(paint: Painter, x: float, y: float, player: str, armed: frozenset[str]) -> None:
    action = f"kick:{player}"
    is_armed = action in armed
    tag = paint.new_tag()
    paint.rect(x - KICK_W / 2, y - KICK_H / 2, KICK_W, KICK_H, theme.ERROR if is_armed else theme.PANEL, tag, radius=6)
    paint.text(x, y, "再按一次確認" if is_armed else "踢出", 13, ARMED_TEXT if is_armed else theme.ERROR,
               bold=True, tag=tag)
    paint.bind(tag, action)
