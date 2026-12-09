import time

import pytest

import server_side.game_server as game_server
from game.client_state import ClientState
from game.game import Game
from game.time_limit import WARNING_SECONDS, clock_text, parse_minutes
from output.labels import header_labels, timer_label
from server_side.cli import cli_monitor
from input.confirm_guard import ConfirmGuard

ANS = "1234"
LIMIT = 600


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def kinds(events):
    return [e.kind for e in events if e.kind != "watch"]


def started_game(limit=LIMIT, players=("a", "b")):
    clock = Clock()
    game = Game(len(ANS), make_ans=lambda _: ANS, clock=clock, time_limit=limit)
    for p in players:
        game.join(p)
        game.enter(p)
    for p in players:
        game.start(p)
    assert game.on
    return game, clock


@pytest.mark.parametrize("seconds, text", [(600, "10:00"), (59.2, "1:00"), (5, "0:05"), (0, "0:00"), (-3, "0:00")])
def test_clock_text(seconds, text):
    assert clock_text(seconds) == text


@pytest.mark.parametrize("text, minutes", [("10", 10), (" 0 ", 0), ("120", 120), ("121", None), ("-1", None), ("x", None)])
def test_parse_minutes(text, minutes):
    assert parse_minutes(text) == minutes


def test_round_counts_down_and_tells_players_the_time_left():
    clock = Clock()
    game = Game(len(ANS), make_ans=lambda _: ANS, clock=clock, time_limit=LIMIT)
    game.join("a")
    game.enter("a")
    start = next(e for e in game.start("a") if e.kind == "start")
    assert start.info["remaining"] == LIMIT
    clock.now = 100
    assert game.remaining() == LIMIT - 100
    game.join("b")
    assert game.enter("b")[1].info["remaining"] == LIMIT - 100


def test_warning_once_then_time_up_ends_the_round():
    game, clock = started_game()
    game.guess("b", ANS)
    clock.now = LIMIT - WARNING_SECONDS - 1
    assert game.tick() == []
    clock.now = LIMIT - WARNING_SECONDS + 1
    warning = game.tick()
    assert kinds(warning) == ["time_warning"] and [e.to for e in warning] == ["a"]
    assert game.tick() == []
    clock.now = LIMIT
    end = game.tick()
    assert kinds(end) == ["round_timeout", "leaderboard"] and end[0].info["ans"] == ANS and not game.on
    assert {row["number"]: row["status"] for row in game.rank.rows()} == {1: "unfinished", 2: "won"}
    assert game.tick() == [] and game.remaining() == 0


def test_no_limit_means_no_countdown():
    game, clock = started_game(limit=0)
    clock.now = 10 ** 6
    assert game.remaining() == 0 and game.tick() == [] and game.on


def test_new_limit_applies_from_the_next_round():
    game, clock = started_game()
    game.time_limit = 60
    clock.now = 100
    assert game.remaining() == LIMIT - 100
    game.force_end()
    for p in ("a", "b"):
        game.enter(p)
    for p in ("a", "b"):
        game.start(p)
    assert game.remaining() == 60


def test_short_rounds_skip_the_warning():
    game, clock = started_game(limit=WARNING_SECONDS)
    clock.now = 1
    assert game.tick() == []


def test_client_counts_down_and_stops_when_time_is_up():
    state = ClientState()
    state.apply("start", {"number": 1, "total": 2, "length": 4, "remaining": 90})
    assert 89 < state.remaining <= 90 and timer_label(state) == "剩 1:30"
    assert header_labels(state)["timer"] == "剩 1:30"
    state.apply("round_timeout", {"winners": 0, "ans": ANS, "total": 2})
    assert not state.on and state.remaining == 0 and timer_label(state) == ""


def test_client_without_limit_shows_no_timer():
    state = ClientState()
    state.apply("start", {"number": 1, "total": 2, "length": 4, "remaining": 0})
    assert timer_label(state) == ""


@pytest.fixture
def server(monkeypatch):
    saved = []
    monkeypatch.setattr(game_server, "update_json", saved.append)
    server = game_server.GameServer()
    server.saved = saved
    return server


def test_host_sets_the_limit_and_it_is_saved(server):
    assert server.set_time_limit(5)
    assert server.game.time_limit == 300 and server.snapshot()["time_limit"] == 300
    assert {"time_limit": 300} in server.saved
    assert not server.set_time_limit(-1) and not server.set_time_limit(999)


def test_terminal_time_command(server):
    guard = ConfirmGuard()
    cli_monitor.handle(server, guard, "time 0")
    assert server.game.time_limit == 0
    cli_monitor.handle(server, guard, "time abc")
    assert server.game.time_limit == 0
