from interface import theme
from output.app.painter import Painter

PANEL_RIGHT = 554
END_W, END_H, END_TOP = 168, 36, 22
TAB_LEFT, TAB_Y, TAB_GAP = 28, 178, 100
ARMED_TEXT = "#ffffff"


def draw_end_button(paint: Painter, on: bool, armed: bool) -> None:
    left = PANEL_RIGHT - END_W
    if not on:
        paint.rect(left, END_TOP, END_W, END_H, theme.BOX_DISABLED, radius=8)
        paint.text(left + END_W / 2, END_TOP + END_H / 2, "強制結束本局", 14, theme.MUTED, bold=True)
        return
    tag = paint.new_tag()
    paint.rect(left, END_TOP, END_W, END_H, theme.ERROR if armed else theme.PANEL, tag, radius=8)
    paint.text(left + END_W / 2, END_TOP + END_H / 2, "再按一次確認結束" if armed else "強制結束本局", 14,
               ARMED_TEXT if armed else theme.ERROR, bold=True, tag=tag)
    paint.bind(tag, "end")


def draw_tabs(paint: Painter, tabs: tuple[tuple[str, str], ...], current: str) -> None:
    for index, (name, label) in enumerate(tabs):
        tag = paint.new_tag()
        active = name == current
        paint.text(TAB_LEFT + index * TAB_GAP, TAB_Y, label, 15, theme.TEXT if active else theme.MUTED,
                   anchor="w", bold=active, tag=tag)
        paint.bind(tag, f"tab:{name}")
