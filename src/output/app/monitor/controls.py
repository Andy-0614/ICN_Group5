from game.time_limit import MAX_MINUTES, SECONDS_PER_MINUTE
from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter

PANEL_RIGHT = 554
END_W, END_H, END_TOP = 168, 36, 22
KICK_ALL_W, KICK_ALL_GAP = 168, 8
TAB_LEFT, TAB_Y, TAB_GAP = 28, 178, 92
ARMED_TEXT = "#ffffff"
STEP_SIZE = 28
LIMIT_VALUE_W = 84


def draw_end_button(paint: Painter, on: bool, armed: bool, lang: str = ZH) -> None:
    left = PANEL_RIGHT - END_W
    if not on:
        paint.rect(left, END_TOP, END_W, END_H, theme.BOX_DISABLED, radius=8)
        paint.text(left + END_W / 2, END_TOP + END_H / 2, ui("end_round", lang), 14, theme.MUTED, bold=True)
        return
    tag = paint.new_tag()
    paint.rect(left, END_TOP, END_W, END_H, theme.ERROR if armed else theme.PANEL, tag, radius=8)
    paint.text(left + END_W / 2, END_TOP + END_H / 2, ui("end_confirm" if armed else "end_round", lang), 14,
               ARMED_TEXT if armed else theme.ERROR, bold=True, tag=tag)
    paint.bind(tag, "end")


# 讓所有人斷線 放在強制結束的左邊 沒有人連線時不能按
def draw_kick_all_button(paint: Painter, connected: int, armed: bool, lang: str = ZH) -> None:
    left = PANEL_RIGHT - END_W - KICK_ALL_GAP - KICK_ALL_W
    center_x, center_y = left + KICK_ALL_W / 2, END_TOP + END_H / 2
    if not connected:
        paint.rect(left, END_TOP, KICK_ALL_W, END_H, theme.BOX_DISABLED, radius=8)
        paint.text(center_x, center_y, ui("kick_all", lang), 14, theme.MUTED, bold=True)
        return
    tag = paint.new_tag()
    paint.rect(left, END_TOP, KICK_ALL_W, END_H, theme.ERROR if armed else theme.PANEL, tag, radius=8)
    paint.text(center_x, center_y, ui("kick_all_confirm" if armed else "kick_all", lang), 14,
               ARMED_TEXT if armed else theme.ERROR, bold=True, tag=tag)
    paint.bind(tag, "kick_all")


def draw_tabs(paint: Painter, tabs: tuple[tuple[str, str], ...], current: str) -> None:
    for index, (name, label) in enumerate(tabs):
        tag = paint.new_tag()
        active = name == current
        paint.text(TAB_LEFT + index * TAB_GAP, TAB_Y, label, 15, theme.TEXT if active else theme.MUTED,
                   anchor="w", bold=active, tag=tag)
        paint.bind(tag, f"tab:{name}")


# 下一局的時間限制 用 − 與 + 一次調一分鐘 0 代表不限時
def draw_time_limit(paint: Painter, seconds: int, lang: str = ZH) -> None:
    minutes = round(seconds / SECONDS_PER_MINUTE)
    plus_x = PANEL_RIGHT - STEP_SIZE / 2
    value_x = plus_x - STEP_SIZE / 2 - LIMIT_VALUE_W / 2
    minus_x = value_x - LIMIT_VALUE_W / 2 - STEP_SIZE / 2
    paint.text(minus_x - STEP_SIZE / 2 - 8, TAB_Y, ui("next_limit_short", lang), 13, theme.MUTED, anchor="e")
    paint.text(value_x, TAB_Y, ui("minutes", lang, count=minutes) if minutes else ui("no_limit", lang), 15, theme.TEXT, bold=True)
    for x, label, value, enabled in ((minus_x, "−", minutes - 1, minutes > 0),
                                     (plus_x, "+", minutes + 1, minutes < MAX_MINUTES)):
        tag = paint.new_tag()
        top = TAB_Y - STEP_SIZE / 2
        paint.rect(x - STEP_SIZE / 2, top, STEP_SIZE, STEP_SIZE, theme.PANEL if enabled else theme.BOX_DISABLED, tag, radius=6)
        paint.text(x, TAB_Y, label, 16, theme.TEXT if enabled else theme.MUTED, bold=True, tag=tag)
        if enabled:
            paint.bind(tag, f"limit:{value}")
