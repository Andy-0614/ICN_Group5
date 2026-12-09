from interface import theme
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 124, 80, 10
STOP_TOP, STOP_H = TOP + CARD_H + GAP, 40
STOP_W = 4 * CARD_W + 3 * GAP


def draw_stats(paint: Painter, data: dict, show_answer: bool) -> None:
    answer = "—" if not data["ans"] else data["ans"] if show_answer else "••••"
    cards = [
        ("狀態", "遊戲進行中" if data["on"] else "等待開始", ""),
        ("連線人數", str(data["connected"]), ""),
        ("猜對人數", f"{data['winners']}/{data['total']}", ""),
        ("答案 點擊顯示", answer, "toggle_answer"),
    ]
    for index, (label, value, action) in enumerate(cards):
        x = LEFT + index * (CARD_W + GAP)
        tag = paint.new_tag()
        paint.rect(x, TOP, CARD_W, CARD_H, theme.PANEL, tag)
        paint.text(x + 14, TOP + 22, label, 12, theme.MUTED, anchor="w", tag=tag)
        paint.text(x + 14, TOP + 54, value, 20, theme.TEXT, anchor="w", bold=True, tag=tag, max_width=CARD_W - 24)
        if action:
            paint.bind(tag, action)
    draw_stop_button(paint, data["on"])


def draw_stop_button(paint: Painter, on: bool) -> None:
    tag = paint.new_tag()
    paint.rect(LEFT, STOP_TOP, STOP_W, STOP_H, theme.ERROR if on else theme.PANEL, tag)
    paint.text(LEFT + STOP_W / 2, STOP_TOP + STOP_H / 2, "停止這場遊戲", 15, theme.BOX_TEXT if on else theme.MUTED,
               bold=True, tag=tag)
    if on:
        paint.bind(tag, "stop_round")
