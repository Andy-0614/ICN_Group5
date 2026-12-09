from interface import theme
from interface.ui_text import DEFAULT_LANG, ui
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 124, 80, 10
STOP_TOP, STOP_H = TOP + CARD_H + GAP, 40
ADMIN_W = 4 * CARD_W + 3 * GAP
STOP_W = (ADMIN_W - GAP) / 2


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
    # 遊戲沒在進行時 不顯示停止按鈕 斷線按鈕佔滿整排
    kick_left, kick_width = LEFT, ADMIN_W
    if data["on"]:
        draw_admin_button(paint, LEFT, STOP_W, ui("m_stop", lang), "stop_round", theme.ERROR, theme.BOX_TEXT)
        kick_left, kick_width = LEFT + STOP_W + GAP, STOP_W
    draw_admin_button(paint, kick_left, kick_width, ui("m_kick", lang), "kick_all" if data["connected"] else "",
                      theme.PANEL, theme.ERROR)


# 沒有 action 時畫成灰色 不能按
def draw_admin_button(paint: Painter, left: float, width: float, text: str, action: str, fill: str, ink: str) -> None:
    tag = paint.new_tag()
    paint.rect(left, STOP_TOP, int(width), STOP_H, fill if action else theme.PANEL, tag)
    paint.text(left + width / 2, STOP_TOP + STOP_H / 2, text, 15, ink if action else theme.MUTED, bold=True, tag=tag)
    if action:
        paint.bind(tag, action)
