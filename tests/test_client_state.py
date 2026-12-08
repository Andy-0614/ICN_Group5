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


def test_mid_round_join_starts_a_fresh_board():
    state = ClientState(round=1, connected=True, history=[{"n": 1, "guess": "1234", "result": "0A0B"}])
    state.apply("joined", {"number": 3, "total": 3, "length": 4, "winners": 1, "first": 2, "rejoin": False})
    assert state.playing and state.number == 3 and state.winners == 1 and state.first == 2
    assert state.round == 2 and state.history == []


def test_rejoin_keeps_the_board():
    history = [{"n": 1, "guess": "5678", "result": "0A0B"}]
    state = ClientState(round=1, on=True, history=list(history), connected=True)
    state.apply("forfeit", {})
    state.apply("joined", {"number": 2, "total": 2, "length": 4, "winners": 0, "first": 0, "rejoin": True})
    assert state.playing and state.round == 1 and state.history == history


def test_someone_else_joining_only_updates_the_total():
    state = ClientState(total=2, notice_id=5)
    state.apply("player_joined", {"number": 3, "total": 3})
    assert state.total == 3 and state.notice_id == 5
