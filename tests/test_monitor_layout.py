import pytest

pytest.importorskip("tkinter")

from interface.ui_text import UI, ui  # noqa: E402
from output.app.monitor import controls, monitor_window, qr_panel  # noqa: E402
from output.app.raster import text_image  # noqa: E402

BUTTON_PAD = 8


def width(text: str, size: int) -> int:
    return text_image(text, size, "#000000", True).width


# 桌面監控最上面一排 標題 讓所有人斷線 強制結束 不能互相蓋住 語言按鈕不能被 QR code 蓋住
def test_monitor_header_items_do_not_overlap():
    w = monitor_window
    end_left = controls.PANEL_RIGHT - controls.END_W
    kick_left = end_left - controls.KICK_ALL_GAP - controls.KICK_ALL_W
    spans = [(w.TITLE_X, w.TITLE_X + width(w.TITLE, w.TITLE_SIZE)), (kick_left, kick_left + controls.KICK_ALL_W),
             (end_left, controls.PANEL_RIGHT), (w.LANG_LEFT, w.LANG_LEFT + w.LANG_W)]
    assert all(left[1] <= right[0] for left, right in zip(spans, spans[1:])), spans
    assert w.LANG_Y + w.LANG_H / 2 <= qr_panel.TOP
    assert w.LANG_LEFT + w.LANG_W <= w.WIDTH


@pytest.mark.parametrize("lang", UI)
def test_monitor_buttons_fit_their_labels(lang):
    for keys, button_w in ((("kick_all", "kick_all_confirm"), controls.KICK_ALL_W), (("end_round", "end_confirm"), controls.END_W)):
        assert all(width(ui(key, lang), 14) + 2 * BUTTON_PAD <= button_w for key in keys), (lang, keys)
