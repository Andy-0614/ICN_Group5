from input.lobby_guard import LobbyGuard


def test_quick_second_tap_on_lobby_button_is_ignored():
    guard = LobbyGuard()
    assert guard.allow("j")
    assert not guard.allow("s")
    assert guard.allow("x")
