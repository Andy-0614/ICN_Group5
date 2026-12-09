import time

import pytest
from flask import Flask

import server_side.game_server as game_server
from input.web.monitor_routes import COOKIE, MonitorActions, register_monitor
from server_side.cli import cli_monitor
from server_side.web.local_player import LocalPlayer

LOOPBACK = ("127.0.0.1", 50001)
TOKEN = "secret"


# 事件經由每個連線自己的佇列送出 要等送達再檢查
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
    return game_server.GameServer()


def players(server, count):
    result = [LocalPlayer(server, LOOPBACK) for _ in range(count)]
    for player in result:
        player.connect()
    return result


def start(server, group):
    for player in group:
        player.send("j")
    for player in group:
        player.send("s")
    assert server.game.on


def test_kick_tells_the_player_and_removes_them(server):
    a, b = players(server, 2)
    digest = a.digest
    assert server.kick(digest)
    assert a.state.notice_kind == "kicked" and a.state.closed
    assert digest not in server.game.user and b.digest in server.game.user


def test_kicked_player_can_connect_again(server):
    (a,) = players(server, 1)
    server.kick(a.digest)
    assert a.connect() and a.digest in server.game.user


def test_kick_unknown_player_is_refused(server):
    assert not server.kick("nobody")


def test_kicking_the_last_player_in_a_round_ends_it(server):
    a, b = players(server, 2)
    start(server, [a, b])
    a.send(server.game.ans)
    server.kick(b.digest)
    assert not server.game.on
    assert wait_for(lambda: a.state.notice_kind == "round_end")


def test_force_end_reaches_every_player(server):
    group = players(server, 3)
    start(server, group[:2])
    assert server.force_end()
    assert wait_for(lambda: all(p.state.notice_kind == "round_stopped" and not p.state.on for p in group))
    assert not server.force_end()


@pytest.fixture
def monitor():
    calls = []
    actions = MonitorActions(snapshot=lambda: {"target": ""}, set_target=lambda _: None,
                             end_round=lambda: calls.append("end") or True,
                             kick=lambda player: calls.append(player) or True,
                             set_time_limit=lambda minutes: calls.append(minutes) or True,
                             clear_leaderboard=lambda: calls.append("clear") or True,
                             kick_all=lambda: calls.append("kick_all") or True)
    app = Flask(__name__)
    register_monitor(app, "page", lambda message: message, TOKEN, actions, lambda _: "")
    return app.test_client(), calls


def test_host_actions_need_the_monitor_token(monitor):
    client, calls = monitor
    assert client.post("/monitor/end").status_code == 403
    assert client.post("/monitor/kick", json={"id": "a"}).status_code == 403
    assert calls == []


def test_host_actions_with_token(monitor):
    client, calls = monitor
    client.set_cookie(COOKIE, TOKEN)
    assert client.post("/monitor/end").get_json() == {"ok": True}
    assert client.post("/monitor/kick", json={"id": "a"}).get_json() == {"ok": True}
    assert client.post("/monitor/kick", json={}).get_json() == {"ok": False}
    assert calls == ["end", "a"]


def test_terminal_end_needs_to_be_typed_twice(server):
    group = players(server, 2)
    start(server, group)
    guard = cli_monitor.ConfirmGuard()
    cli_monitor.handle(server, guard, "end")
    assert server.game.on
    cli_monitor.handle(server, guard, "end")
    assert not server.game.on


def test_rename_over_the_wire_and_duplicate_rejected(server):
    a, b = players(server, 2)
    a.send("n Andy")
    b.send("n andy")
    assert wait_for(lambda: a.state.name == "Andy")
    assert wait_for(lambda: b.state.notice_kind == "name_taken") and b.state.name == ""


def test_monitor_time_limit_route(monitor):
    client, calls = monitor
    client.set_cookie(COOKIE, TOKEN)
    assert client.post("/monitor/time_limit", json={"minutes": "15"}).get_json() == {"ok": True}
    assert client.post("/monitor/time_limit", json={"minutes": "-2"}).get_json() == {"ok": False}
    assert calls == [15]


def test_monitor_clear_leaderboard_route(monitor):
    client, calls = monitor
    assert client.post("/monitor/leaderboard/clear").status_code == 403
    client.set_cookie(COOKIE, TOKEN)
    assert client.post("/monitor/leaderboard/clear").get_json() == {"ok": True}
    assert calls == ["clear"]


def test_kick_all_disconnects_every_player(server):
    a, b = players(server, 2)
    assert server.kick_all()
    assert a.state.notice_kind == "kicked" and a.state.closed
    assert b.state.notice_kind == "kicked" and b.state.closed
    assert not server.game.user


def test_kick_all_with_nobody_connected_is_refused(server):
    assert not server.kick_all()


def test_kicked_everyone_can_connect_again(server):
    a, b = players(server, 2)
    server.kick_all()
    assert a.connect() and b.connect()
    assert len(server.game.user) == 2


def test_monitor_kick_all_route(monitor):
    client, calls = monitor
    assert client.post("/monitor/kick_all").status_code == 403
    client.set_cookie(COOKIE, TOKEN)
    assert client.post("/monitor/kick_all").get_json() == {"ok": True}
    assert calls == ["kick_all"]


def test_terminal_kick_all_needs_to_be_typed_twice(server):
    players(server, 2)
    guard = cli_monitor.ConfirmGuard()
    cli_monitor.handle(server, guard, "kickall")
    assert len(server.game.user) == 2
    cli_monitor.handle(server, guard, "kickall")
    assert not server.game.user
