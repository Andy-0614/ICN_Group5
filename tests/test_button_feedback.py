from pathlib import Path

import pytest

from output.web.monitor.monitor_page import build_login_page, build_monitor_page
from output.web.web_view import build_page

WEB = Path(__file__).resolve().parent.parent / "src" / "output" / "web"
PAGES = {"page": build_page, "monitor": build_monitor_page, "login": build_login_page}


@pytest.mark.parametrize("page", PAGES)
def test_press_feedback_respects_reduced_motion(page):
    text = PAGES[page]()
    assert ":active" in text or "[data-pressed" in text
    assert "prefers-reduced-motion: reduce" in text


@pytest.mark.parametrize("page", ["page", "monitor"])
def test_click_effects_exist(page):
    text = PAGES[page]()
    assert "translateY(1px) scale(0.95)" in text
    assert "scale(1.04)" in text
    assert "button-shake" in text
    assert "function shake(" in text and "function flashText(" in text


def test_digit_boxes_clear_only_their_own_slot():
    text = (WEB / "page.html").read_text(encoding="utf-8")
    assert "box.dataset.slot = i" in text
    assert "clearSlot(Number(target.dataset.slot))" in text
    assert 'TAPPABLE = "button, .box"' in text
