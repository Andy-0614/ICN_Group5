from env.net_config import TCP, UDP
from game.time_limit import clock_text
from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter

LEFT, TOP, CARD_W, CARD_H, GAP = 28, 76, 98, 80, 9
INFO_Y = 604


def status_text(data: dict, lang: str = ZH) -> str:
    if not data["on"]:
        return ui("waiting", lang)
    return ui("timer", lang, clock=clock_text(data["remaining"])) if data["remaining"] else ui("status_on", lang)


def other_mode(mode: str) -> str:
    return UDP if mode == TCP else TCP


# 傳輸協定卡片 點一下要再點一次確認 因為切換會讓 socket 玩家斷線
def mode_value(data: dict, armed: frozenset[str], lang: str) -> tuple[str, str]:
    target = other_mode(data["net"]["mode"])
    action = f"mode:{target}"
    return (ui("net_mode_confirm", lang, mode=target) if action in armed else data["net"]["mode"]), action


# 網路設定一行 照 ICN_config.json 的欄位名稱顯示
def info_line(net: dict) -> str:
    return (f"mode={net['mode']}  "
            f"linkRateMbps={net['linkRateMbps']:g}  pingSeconds={net['pingSeconds']:g}  port={net['port']}")


def draw_stats(paint: Painter, data: dict, show_answer: bool, lang: str = ZH,
               armed: frozenset[str] = frozenset()) -> None:
    answer = "—" if not data["ans"] else data["ans"] if show_answer else "••••"
    cards = [
        (ui("status", lang), status_text(data, lang), ""),
        (ui("connected_count", lang), str(data["connected"]), ""),
        (ui("winners_count", lang), f"{data['winners']}/{data['total']}", ""),
        (ui("answer_label", lang), answer, "toggle_answer"),
        (ui("net_mode", lang), *mode_value(data, armed, lang)),
    ]
    for index, (label, value, action) in enumerate(cards):
        x = LEFT + index * (CARD_W + GAP)
        tag = paint.new_tag()
        paint.rect(x, TOP, CARD_W, CARD_H, theme.PANEL, tag)
        paint.text(x + 12, TOP + 22, label, 12, theme.MUTED, anchor="w", tag=tag, max_width=CARD_W - 20)
        paint.text(x + 12, TOP + 54, value, 20, theme.TEXT, anchor="w", bold=True, tag=tag, max_width=CARD_W - 20)
        if action:
            paint.bind(tag, action)
    paint.text(LEFT, INFO_Y, info_line(data["net"]), 11, theme.MUTED, anchor="w")
