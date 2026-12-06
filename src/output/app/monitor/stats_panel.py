from interface import theme
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 124, 80, 10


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
