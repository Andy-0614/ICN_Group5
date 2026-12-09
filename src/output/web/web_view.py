import re
from pathlib import Path

from client_side.client_session import ClientSession
from game.note_marks import DOUBLE_TAP_SECONDS
from input.lobby_guard import LOBBY_GUARD_SECONDS
import json

from interface import theme
from interface.ui_text import DEFAULT_LANG, STATUS, UI
from output.app_icon import favicon_data_uri
from output.icon_metrics import icon_em_for_text
from output.labels import header_labels


TEMPLATE = Path(__file__).with_name("page.html")
ICON_NAMES = ("x", "play", "log-in", "keyboard", "notebook-text", "send", "globe", "circle-help")
COLORS = {name: getattr(theme, name) for name in ("BG", "PANEL", "LINE", "TEXT", "MUTED", "BOX", "BOX_DISABLED",
                                                "BOX_TEXT", "KEY", "PLAYER", "ACCENT", "MAYBE", "EXCLUDED", "WARN", "ERROR",
                                                "OUTER")}
MS_PER_SECOND = 1000


def icon_svg(name: str) -> str:
    text = (theme.ICONS / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def build_page() -> str:
    page = TEMPLATE.read_text(encoding="utf-8")
    for name in ICON_NAMES:
        page = page.replace(f"__ICON_{name}__", icon_svg(name))
    for name, color in COLORS.items():
        page = page.replace(f"__{name}__", color)
    page = page.replace("__FAVICON__", favicon_data_uri()).replace("__SHADE__", theme.SHADE)
    page = page.replace("__STATUS__", json.dumps(STATUS, ensure_ascii=False))
    page = page.replace("__LOBBY_GUARD_MS__", str(round(LOBBY_GUARD_SECONDS * MS_PER_SECOND)))
    page = page.replace("__X_SIZE_EM__", str(icon_em_for_text("x")))
    page = page.replace("__UI_TEXT__", json.dumps(UI, ensure_ascii=False)).replace("__DEFAULT_LANG__", DEFAULT_LANG)
    return page.replace("__DOUBLE_TAP_MS__", str(round(DOUBLE_TAP_SECONDS * MS_PER_SECOND)))


class WebView:
    def __init__(self, session: ClientSession) -> None:
        self.session = session

    def snapshot(self, lang: str = DEFAULT_LANG) -> dict:
        with self.session.lock:
            state = self.session.state
            return {"version": self.session.version, "state": state.to_dict(), "labels": header_labels(state, lang),
                    "default_target": self.session.default_target}
