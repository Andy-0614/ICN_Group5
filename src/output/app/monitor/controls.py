from game.time_limit import MAX_MINUTES, SECONDS_PER_MINUTE
from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter

PANEL_RIGHT = 554
# 兩個按鈕都在標題右邊 寬度要放得下最長的英文確認文字 又不能壓到標題
END_W, END_H, END_TOP = 136, 36, 22
KICK_ALL_W, KICK_ALL_GAP = 190, 8
TAB_LEFT, TAB_Y, TAB_GAP = 28, 178, 92
ARMED_TEXT = "#ffffff"
STEP_SIZE = 28
LIMIT_VALUE_W = 84


# 要按兩次才算數的紅字按鈕 第一次按下變成紅底的確認狀態 keys 是平常與確認時的文字
def danger_button(paint: Painter, box: tuple[float, float, int, int], keys: tuple[str, str], armed: bool, action: str,
                  lang: str = ZH, enabled: bool = True, size: int = 14, radius: int = 8) -> None:
    left, top, width, height = box
    center_x, center_y = left + width / 2, top + height / 2
    if not enabled:
        paint.rect(left, top, width, height, theme.BOX_DISABLED, radius=radius)
        paint.text(center_x, center_y, ui(keys[0], lang), size, theme.MUTED, bold=True)
        return
    tag = paint.new_tag()
    paint.rect(left, top, width, height, theme.ERROR if armed else theme.PANEL, tag, radius=radius)
    paint.text(center_x, center_y, ui(keys[1] if armed else keys[0], lang), size, ARMED_TEXT if armed else theme.ERROR,
               bold=True, tag=tag)
    paint.bind(tag, action)


def draw_end_button(paint: Painter, on: bool, armed: bool, lang: str = ZH) -> None:
    danger_button(paint, (PANEL_RIGHT - END_W, END_TOP, END_W, END_H), ("end_round", "end_confirm"), armed, "end", lang,
                  enabled=on)


# 讓所有人斷線 放在強制結束的左邊 沒有人連線時不能按
def draw_kick_all_button(paint: Painter, connected: int, armed: bool, lang: str = ZH) -> None:
    left = PANEL_RIGHT - END_W - KICK_ALL_GAP - KICK_ALL_W
    danger_button(paint, (left, END_TOP, KICK_ALL_W, END_H), ("kick_all", "kick_all_confirm"), armed, "kick_all", lang,
                  enabled=connected > 0)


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
