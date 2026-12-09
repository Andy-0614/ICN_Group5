import threading
import time

import pytest

import server_side.game_server as game_server
from game.client_state import ClientState
from game.reconnect import parse_resume_command
from interface.protocol import decode
from server_side.web.web_players import STALE_SECONDS, WebPlayers

ADDR = ("127.0.0.1", 50002)


# 假的 TCP 連線 記下收到的事件
class FakeChannel:
    def __init__(self):
        self.events = []
        self.closed = threading.Event()
        self.state = ClientState()

    def send_message(self, text):
        kind, info = decode(text)
        self.events.append((kind, info))
        self.state.apply(kind, info)

    def close(self):
        self.closed.set()

    def kinds(self):
        return [kind for kind, _ in self.events]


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
    server = game_server.GameServer()
    server.game.guess_delay = 0
    return server


def connect(server):
    channel = FakeChannel()
    digest = server.attach(channel, ADDR, resumable=True)
    assert wait_for(lambda: "welcome" in channel.kinds())
    return channel, digest, channel.events[0][1]["token"]


def drop(server, digest, channel):
    server.detach(digest, ADDR, keep_seat=True, channel=channel)


def test_parse_resume_command():
    assert parse_resume_command("resume abc") == "abc"
    assert parse_resume_command("RESUME  abc ") == "abc"
    assert parse_resume_command("resume") is None
    assert parse_resume_command("1234") is None


def test_welcome_carries_token_and_grace(server):
    channel, _, token = connect(server)
    assert token and channel.events[0][1]["grace"] == server.grace


def test_drop_mid_round_and_come_back(server):
    a, a_id, token = connect(server)
    b, b_id, _ = connect(server)
    for digest in (a_id, b_id):
        server.on_message(digest, ADDR, "j")
    for digest in (a_id, b_id):
        server.on_message(digest, ADDR, "s")
    server.on_message(a_id, ADDR, "5678")
    drop(server, a_id, a)
    assert a_id in server.game.offline and a_id in server.game.playing

    again, new_id, _ = connect(server)
    assert server.resume(new_id, token) == a_id
    assert new_id not in server.game.user and a_id not in server.game.offline
    assert wait_for(lambda: "resumed" in again.kinds())
    info = dict(again.events)["resumed"]
    assert info["number"] == 1 and info["on"] and info["token"] == token
    server.on_message(a_id, ADDR, server.game.ans)
    assert wait_for(lambda: "win" in again.kinds())


def test_drop_in_lobby_loses_ready(server):
    a, a_id, token = connect(server)
    server.on_message(a_id, ADDR, "j")
    server.on_message(a_id, ADDR, "s")
    drop(server, a_id, a)
    again, new_id, _ = connect(server)
    server.resume(new_id, token)
    assert wait_for(lambda: "resumed" in again.kinds())
    assert not again.state.entered and not again.state.ready


def test_seat_is_freed_after_the_grace_period(server):
    server.grace = 0.1
    a, a_id, token = connect(server)
    drop(server, a_id, a)
    assert wait_for(lambda: a_id not in server.game.user)
    again, new_id, _ = connect(server)
    assert server.resume(new_id, token) == new_id
    assert wait_for(lambda: "resume_failed" in again.kinds())


def test_quit_and_kick_leave_right_away(server):
    a, a_id, _ = connect(server)
    b, b_id, _ = connect(server)
    assert server.on_message(a_id, ADDR, "q") is False
    drop(server, a_id, a)
    assert a_id not in server.game.user
    server.kick(b_id)
    drop(server, b_id, b)
    assert b_id not in server.game.user


def test_kicking_an_offline_player_frees_the_seat(server):
    a, a_id, token = connect(server)
    drop(server, a_id, a)
    assert server.snapshot()["players"][0]["status"] == "offline"
    assert server.kick(a_id)
    assert a_id not in server.game.user and token not in server.tokens


def test_new_connection_takes_over_a_seat_the_server_still_thinks_is_online(server):
    a, a_id, token = connect(server)
    again, new_id, _ = connect(server)
    assert server.resume(new_id, token) == a_id
    assert a.closed.is_set()
    drop(server, a_id, a)
    assert a_id in server.game.user and a_id not in server.game.offline
    assert wait_for(lambda: "resumed" in again.kinds())


def test_someone_else_cannot_resume_with_a_wrong_token(server):
    a, a_id, _ = connect(server)
    drop(server, a_id, a)
    other, other_id, _ = connect(server)
    assert server.resume(other_id, "not-a-token") == other_id
    assert a_id in server.game.offline


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_web_player_is_kept_while_the_page_is_away(server):
    clock = Clock()
    web = WebPlayers(server, clock=clock)
    view = web.view_for("sid", ADDR)
    digest = view.session.digest
    clock.now = STALE_SECONDS + 1
    web.sweep()
    assert digest in server.game.offline
    assert web.view_for("sid", ADDR) is view and digest not in server.game.offline
    assert wait_for(lambda: view.session.state.notice_kind == "resumed")
    clock.now += STALE_SECONDS + server.grace + 1
    web.sweep()
    assert digest not in server.game.user and "sid" not in web.views
