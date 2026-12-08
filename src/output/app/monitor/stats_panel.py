from game.time_limit import clock_text
from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 124, 80, 10


def status_text(data: dict, lang: str = ZH) -> str:
    if not data["on"]:
        return ui("waiting", lang)
    return ui("timer", lang, clock=clock_text(data["remaining"])) if data["remaining"] else ui("status_on", lang)


def draw_stats(paint: Painter, data: dict, show_answer: bool, lang: str = ZH) -> None:
    answer = "—" if not data["ans"] else data["ans"] if show_answer else "••••"
    cards = [
        (ui("status", lang), status_text(data, lang), ""),
        (ui("connected_count", lang), str(data["connected"]), ""),
        (ui("winners_count", lang), f"{data['winners']}/{data['total']}", ""),
        (ui("answer_label", lang), answer, "toggle_answer"),
    ]
    for index, (label, value, action) in enumerate(cards):
        x = LEFT + index * (CARD_W + GAP)
        tag = paint.new_tag()
        paint.rect(x, TOP, CARD_W, CARD_H, theme.PANEL, tag)
        paint.text(x + 14, TOP + 22, label, 12, theme.MUTED, anchor="w", tag=tag)
        paint.text(x + 14, TOP + 54, value, 20, theme.TEXT, anchor="w", bold=True, tag=tag, max_width=CARD_W - 24)
        if action:
            paint.bind(tag, action)
