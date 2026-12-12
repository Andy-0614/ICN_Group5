import json
from html import escape
from pathlib import Path

from game.time_limit import MAX_MINUTES
from input.confirm_guard import CONFIRM_SECONDS
from interface.ui_text import PLAYER_STATUS, STATUS
from output.web.web_view import fill_common

FOLDER = Path(__file__).parent
SECTIONS = ("stats", "rank", "players", "leaderboard", "qr_panel")
MS_PER_SECOND = 1000


def build_monitor_page() -> str:
    page = (FOLDER / "monitor.html").read_text(encoding="utf-8")
    for name in SECTIONS:
        page = page.replace(f"__SECTION_{name}__", (FOLDER / f"{name}.html").read_text(encoding="utf-8"))
    page = page.replace("__STATUS__", json.dumps(STATUS, ensure_ascii=False))
    page = page.replace("__PLAYER_STATUS__", json.dumps(PLAYER_STATUS, ensure_ascii=False))
    page = page.replace("__CONFIRM_MS__", str(CONFIRM_SECONDS * MS_PER_SECOND))
    page = page.replace("__MAX_MINUTES__", str(MAX_MINUTES))
    return fill_common(page)


def build_login_page(message: str = "") -> str:
    page = fill_common((FOLDER / "login.html").read_text(encoding="utf-8"))
    return page.replace("__MESSAGE__", escape(message))


def build_auto_login(action: str, token: str) -> str:
    page = (FOLDER / "auto_login.html").read_text(encoding="utf-8")
    return page.replace("__ACTION__", escape(action)).replace("__TOKEN__", escape(token))
