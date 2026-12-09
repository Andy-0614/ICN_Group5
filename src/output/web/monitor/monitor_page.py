import json
from html import escape
from pathlib import Path

from interface import theme
from interface.ui_text import DEFAULT_LANG, STATUS, UI
from output.app_icon import favicon_data_uri
from output.web.web_view import icon_svg

FOLDER = Path(__file__).parent
SECTIONS = ("stats", "rank", "qr_panel")
COLORS = {name: getattr(theme, name) for name in ("BG", "PANEL", "LINE", "TEXT", "MUTED", "BOX", "BOX_TEXT",
                                                "PLAYER", "ACCENT", "WARN", "ERROR", "OUTER")}


def build_monitor_page() -> str:
    page = (FOLDER / "monitor.html").read_text(encoding="utf-8")
    for name in SECTIONS:
        page = page.replace(f"__SECTION_{name}__", (FOLDER / f"{name}.html").read_text(encoding="utf-8"))
    page = page.replace("__STATUS__", json.dumps(STATUS, ensure_ascii=False))
    return fill_colors(fill_i18n(page))


# message 是 ui_text 的 key 空字串代表沒有錯誤
def build_login_page(message: str = "") -> str:
    page = (FOLDER / "login.html").read_text(encoding="utf-8")
    page = fill_i18n(page).replace("__MESSAGE__", escape(message))
    return fill_colors(page)


def fill_i18n(page: str) -> str:
    page = page.replace("__UI_TEXT__", json.dumps(UI, ensure_ascii=False)).replace("__DEFAULT_LANG__", DEFAULT_LANG)
    return page.replace("__ICON_globe__", icon_svg("globe"))


def build_auto_login(action: str, token: str) -> str:
    page = (FOLDER / "auto_login.html").read_text(encoding="utf-8")
    return page.replace("__ACTION__", escape(action)).replace("__TOKEN__", escape(token))


def fill_colors(page: str) -> str:
    for name, color in COLORS.items():
        page = page.replace(f"__{name}__", color)
    return page.replace("__FAVICON__", favicon_data_uri())
