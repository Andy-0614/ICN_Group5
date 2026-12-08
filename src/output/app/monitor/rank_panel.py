from interface import theme
from interface.i18n_zh import STATUS
from output.app.painter import Painter

LEFT, RIGHT, TOP, ROW_H = 28, 554, 214, 40
HEADERS = ("答對順序", "玩家", "猜了幾次", "狀態")
CELL_PAD = 8


def column_width(columns: int = len(HEADERS)) -> float:
    return (RIGHT - LEFT) / columns


def column_x(index: int, columns: int = len(HEADERS)) -> float:
    return LEFT + column_width(columns) * (index + 0.5)


def row_color(player: dict) -> str:
    if player["order"]:
        return theme.ACCENT
    return theme.MUTED if player["status"] == "left" else theme.TEXT


def draw_rank(paint: Painter, data: dict) -> None:
    for index, header in enumerate(HEADERS):
        paint.text(column_x(index), TOP, header, 13, theme.MUTED)
    paint.line(LEFT, TOP + 18, RIGHT, theme.LINE)
    if not data["rank"]:
        paint.text((LEFT + RIGHT) / 2, TOP + 70, "還沒有開始過遊戲", 15, theme.MUTED)
        return
    for row, player in enumerate(data["rank"]):
        y = TOP + 44 + row * ROW_H
        who = f"{player['name']}（{player['number']} 號）" if player["name"] else f"{player['number']} 號"
        values = (player["order"] or "—", who, player["guesses"], STATUS[player["status"]])
        for index, value in enumerate(values):
            paint.text(column_x(index), y, str(value), 16, row_color(player), max_width=column_width() - CELL_PAD)
        paint.line(LEFT, y + ROW_H / 2, RIGHT, theme.LINE)
