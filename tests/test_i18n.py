import re
from pathlib import Path

import pytest

import env.lang as lang_module
from env.lang import other_lang, pick_lang, split_lang_arg
from game.client_state import ClientState
from interface.messages import EN, ZH
from interface.ui_text import PLAYER_STATUS, STATUS, UI, ui
from output.labels import header_labels
from output.web.web_view import WebView

WEB = Path(__file__).resolve().parent.parent / "src" / "output" / "web"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def test_both_languages_have_the_same_keys_and_placeholders():
    assert set(UI[ZH]) == set(UI[EN])
    for key in UI[ZH]:
        assert set(PLACEHOLDER.findall(UI[ZH][key])) == set(PLACEHOLDER.findall(UI[EN][key])), key
    assert set(STATUS[ZH]) == set(STATUS[EN])
    assert set(PLAYER_STATUS[ZH]) == set(PLAYER_STATUS[EN])


# 網頁裡用到的 key 都要在字串表裡 打錯字時這裡會抓到
@pytest.mark.parametrize("page", ["page.html", "monitor/monitor.html", "monitor/stats.html", "monitor/rank.html",
                                  "monitor/players.html", "monitor/leaderboard.html", "monitor/qr_panel.html",
                                  "monitor/login.html"])
def test_web_pages_only_use_known_keys(page):
    text = (WEB / page).read_text(encoding="utf-8")
    keys = set(re.findall(r'data-i18n(?:-title|-placeholder)?="(\w+)"', text))
    keys |= set(re.findall(r'\bt\("(\w+)"', text))
    for line in text.splitlines():
        if "t(" in line:
            keys |= set(re.findall(r'[?:]\s*"([a-z_]+)"', line))
    keys = {key for key in keys if not key.startswith("__")}
    assert keys and keys <= set(UI[EN]), keys - set(UI[EN])


def test_ui_fills_values():
    assert ui("timer", EN, clock="1:30") == "1:30 left"
    assert ui("timer", ZH, clock="1:30") == "剩 1:30"


def test_header_labels_in_english():
    state = ClientState(number=3, total=4, winners=1, first=2, on=True)
    labels = header_labels(state, EN)
    assert labels["number"] == "Player 3"
    assert labels["first"] == "First: #2"
    assert labels["winners"] == "Solved 1/4"
    assert labels["lobby"] == "Round in progress"
    lobby = header_labels(ClientState(entered_count=1, ready_count=0, connected_count=3), EN)["lobby"]
    assert lobby == "Entered 1/3  Ready 0/1"
    assert header_labels(ClientState(name="Andy", number=2), EN)["number"] == "Andy · #2"


def test_split_lang_arg():
    assert split_lang_arg(["app"]) == (["app"], None)
    assert split_lang_arg(["app", "--lang", "en"]) == (["app"], "en")
    assert split_lang_arg(["--lang", "zh", "web", "8000"]) == (["web", "8000"], "zh")
    assert split_lang_arg(["cli", "--lang", "fr"]) == (["cli"], "")
    assert split_lang_arg(["cli", "--lang"]) == (["cli"], "")


def test_pick_lang_prefers_argument_then_saved_then_system(monkeypatch):
    saved = {}
    monkeypatch.setattr(lang_module, "load_json", lambda: dict(saved))
    monkeypatch.setattr(lang_module, "update_json", saved.update)
    monkeypatch.setattr(lang_module, "system_lang", lambda: EN)
    assert pick_lang() == EN
    assert pick_lang(ZH) == ZH and saved == {"lang": ZH}
    assert pick_lang() == ZH
    assert other_lang(ZH) == EN and other_lang(EN) == ZH


class FakeSession:
    def __init__(self):
        import threading
        self.lock = threading.Lock()
        self.version = 1
        self.default_target = ""
        self.state = ClientState(connected=True)
        self.state.apply("named", {"name": "Andy"})


def test_web_state_labels_follow_the_requested_language():
    view = WebView(FakeSession())
    assert view.snapshot("en")["labels"]["notice"] == "your name is now Andy"
    assert view.snapshot("zh")["labels"]["notice"] == "你的名字是 Andy"
    assert view.snapshot("xx")["labels"]["notice"] == "你的名字是 Andy"
