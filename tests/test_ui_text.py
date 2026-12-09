from game.client_state import ClientState
from interface.messages import EN, ZH
from interface.ui_text import UI, next_lang, pick_lang, ui
from output.labels import header_labels


def test_every_language_has_the_same_keys():
    assert set(UI[ZH]) == set(UI[EN])


def test_fill_and_fallback():
    assert ui("number", EN, number=3) == "Player 3"
    assert ui("number", "xx", number=3) == "3 號玩家"
    assert pick_lang("") == ZH


def test_next_lang_cycles():
    assert next_lang(ZH) == EN
    assert next_lang(EN) == ZH


def test_labels_follow_language():
    state = ClientState(number=2, ready_count=1, connected_count=3)
    assert header_labels(state, EN)["lobby"] == "Ready 1/3"
    assert header_labels(state, ZH)["number"] == "2 號玩家"
