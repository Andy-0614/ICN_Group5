import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "src" / "output" / "web"
PAGES = ["page.html", "monitor/monitor.html", "monitor/stats.html", "monitor/players.html", "monitor/login.html"]
STATE_SELECTOR = re.compile(r":hover|:active|:focus|\.armed|\.selected|:disabled|\[data-state|\[data-pressed")
COLOR_PROPERTY = re.compile(r"(?<![-\w])(color|background|background-color|border-color|box-shadow|filter|opacity)\s*:")
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def state_rules_that_change_color(text: str) -> list[str]:
    found = []
    for selector, body in RULE.findall(text):
        if STATE_SELECTOR.search(selector) and COLOR_PROPERTY.search(body):
            found.append(selector.strip())
    return found


@pytest.mark.parametrize("page", PAGES)
def test_button_states_never_change_colors(page):
    text = (WEB / page).read_text(encoding="utf-8")
    assert state_rules_that_change_color(text) == []


@pytest.mark.parametrize("page", ["page.html", "monitor/monitor.html", "monitor/login.html"])
def test_press_feedback_respects_reduced_motion(page):
    text = (WEB / page).read_text(encoding="utf-8")
    assert ":active" in text or "[data-pressed" in text
    assert "prefers-reduced-motion: reduce" in text


def test_digit_boxes_clear_only_their_own_slot():
    text = (WEB / "page.html").read_text(encoding="utf-8")
    assert "box.dataset.slot = i" in text
    assert "clearSlot(Number(target.dataset.slot))" in text
    assert 'TAPPABLE = "button, .box"' in text
