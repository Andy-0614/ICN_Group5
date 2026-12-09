from interface import theme
from interface.ui_text import DEFAULT_LANG, ui
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 124, 80, 10
STOP_TOP, STOP_H = TOP + CARD_H + GAP, 40
STOP_W = 4 * CARD_W + 3 * GAP


def draw_stats(paint: Painter, data: dict, show_answer: bool, lang: str = DEFAULT_LANG) -> None:
    answer = "—" if not data["ans"] else data["ans"] if show_answer else "••••"
    cards = [
        (ui("m_status", lang), ui("m_on" if data["on"] else "m_waiting", lang), ""),
        (ui("m_connected", lang), str(data["connected"]), ""),
        (ui("m_winners", lang), f"{data['winners']}/{data['total']}", ""),
        (ui("m_answer", lang), answer, "toggle_answer"),
    ]
    for index, (label, value, action) in enumerate(cards):
        x = LEFT + index * (CARD_W + GAP)
        tag = paint.new_tag()
        paint.rect(x, TOP, CARD_W, CARD_H, theme.PANEL, tag)
        paint.text(x + 14, TOP + 22, label, 12, theme.MUTED, anchor="w", tag=tag)
        paint.text(x + 14, TOP + 54, value, 20, theme.TEXT, anchor="w", bold=True, tag=tag, max_width=CARD_W - 24)
        if action:
            paint.bind(tag, action)
    draw_stop_button(paint, data["on"], lang)


def draw_stop_button(paint: Painter, on: bool, lang: str) -> None:
    tag = paint.new_tag()
    paint.rect(LEFT, STOP_TOP, STOP_W, STOP_H, theme.ERROR if on else theme.PANEL, tag)
    paint.text(LEFT + STOP_W / 2, STOP_TOP + STOP_H / 2, ui("m_stop", lang), 15, theme.BOX_TEXT if on else theme.MUTED,
               bold=True, tag=tag)
    if on:
        paint.bind(tag, "stop_round")
