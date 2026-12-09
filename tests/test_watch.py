import time

import pytest

from game.client_state import ClientState
from server_side import game_server
from server_side.web.local_player import LocalPlayer

LOOPBACK = ("127.0.0.1", 50001)


def wait_for(condition, timeout=2):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(game_server, "update_json", lambda _: None)
    monkeypatch.setattr(game_server, "save_stats", lambda _: None)
    result = game_server.GameServer()
    result.game.guess_delay = 0
    return result


def started_round(server):
    group = [LocalPlayer(server, LOOPBACK) for _ in range(2)]
    for player in group:
        player.connect()
    for player in group:
        player.send("j")
    for player in group:
        player.send("s")
    assert server.game.on
    return group


def test_player_who_won_can_watch_the_other_over_the_wire(server):
    a, b = started_round(server)
    b.send("5678")
    a.send(server.game.ans)
    assert wait_for(lambda: a.state.watching)
    a.send(f"w{b.state.number}")
    assert wait_for(lambda: [row["guess"] for row in a.state.watch_history] == ["5678"])
    b.send("5679")
    assert wait_for(lambda: [row["guess"] for row in a.state.watch_history] == ["5679", "5678"])


def test_player_still_guessing_cannot_watch(server):
    a, b = started_round(server)
    a.send(f"w{b.state.number}")
    assert wait_for(lambda: a.state.notice_kind == "cannot_watch")
    assert not a.state.watching


def test_everyone_watches_after_the_round_ends(server):
    a, b = started_round(server)
    server.force_end()
    assert wait_for(lambda: a.state.watching and b.state.watching)
    assert len(a.state.players) == 2


def test_client_state_clears_the_watch_when_a_new_round_starts():
    state = ClientState()
    state.apply("welcome", {"on": False, "length": 4})
    state.apply("watch", {"number": 2, "history": [{"n": 1, "guess": "1234", "result": "1A0B"}],
                          "players": [{"number": 1, "name": "", "status": "won", "guesses": 1}]})
    assert state.watching and state.watch_number == 2
    state.apply("start", {"number": 1, "total": 2, "length": 4})
    assert state.watch_number == 0 and not state.watch_history and not state.players
    assert not state.watching
