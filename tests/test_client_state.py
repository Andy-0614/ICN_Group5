from game.client_state import ClientState


def test_lobby_event_updates_round_flag_for_spectators():
    state = ClientState()
    state.apply("lobby", {"entered": 0, "ready": 0, "connected": 3, "on": True})
    assert state.on and not state.playing
    state.apply("lobby", {"entered": 0, "ready": 0, "connected": 3, "on": False})
    assert not state.on


def test_lobby_event_without_round_flag_keeps_it():
    state = ClientState(on=True)
    state.apply("lobby", {"entered": 1, "ready": 0, "connected": 2})
    assert state.on
