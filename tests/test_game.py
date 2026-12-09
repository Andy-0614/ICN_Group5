import pytest

from game.game import MAX_LENGTH, Game
from interface.types import ALL

ANS = "1234"


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def kinds(events, to=None):
    return [e.kind for e in events if to is None or e.to == to]


def new_game(players=("a", "b"), delay=0, clock=None):
    game = Game(len(ANS), make_ans=lambda _: ANS, guess_delay=delay, clock=clock or Clock())
    for p in players:
        game.join(p)
    return game


def start_round(game, players=("a", "b")):
    events = []
    for p in players:
        events = game.start(p)
    return events


@pytest.mark.parametrize("length", [0, MAX_LENGTH + 1])
def test_length_out_of_range(length):
    with pytest.raises(ValueError):
        Game(length)


def test_join_twice_is_rejected():
    game = new_game(players=("a",))
    assert game.join("a") is None


def test_round_starts_only_when_everyone_is_ready():
    game = new_game()
    assert "start" not in kinds(game.start("a"))
    assert not game.on
    events = game.start("b")
    assert game.on and game.ans == ANS
    assert kinds(events).count("start") == 2
    assert {e.info["number"] for e in events if e.kind == "start"} == {1, 2}


def test_pressing_start_again_cancels_ready():
    game = new_game()
    game.start("a")
    assert kinds(game.start("a"), to="a") == ["unready"]
    assert "a" not in game.ready


def test_ready_during_round_is_busy():
    game = new_game()
    start_round(game)
    assert kinds(game.start("a")) == ["busy"]


def test_guess_before_start():
    game = new_game()
    assert kinds(game.guess("a", ANS)) == ["not_started"]


def test_guess_returns_result():
    game = new_game()
    start_round(game)
    events = game.guess("a", "1253")
    assert events[0].kind == "result"
    assert events[0].info == {"guess": "1253", "result": "2A1B"}


def test_cooldown_blocks_fast_guesses():
    clock = Clock()
    game = new_game(delay=3, clock=clock)
    start_round(game)
    game.guess("a", "5678")
    clock.now = 1
    events = game.guess("a", "5679")
    assert events[0].kind == "too_fast" and events[0].info == {"wait": 2}
    clock.now = 3
    assert game.guess("a", "5679")[0].kind == "result"


def test_invalid_guess_does_not_start_cooldown():
    clock = Clock()
    game = new_game(delay=3, clock=clock)
    start_round(game)
    game.guess("a", "11")
    assert game.guess("a", "5678")[0].kind == "result"


def test_win_and_round_end():
    game = new_game()
    start_round(game)
    events = game.guess("a", ANS)
    assert kinds(events) == ["result", "win", "someone_won", "watch"]
    assert game.first == game.user["a"]
    assert kinds(game.guess("a", ANS)) == ["already_won"]
    events = game.guess("b", ANS)
    assert "round_end" in kinds(events, to=ALL)
    assert not game.on
    assert [row["order"] for row in game.rank.rows()] == [1, 2]


def test_forfeit_lets_round_end():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    events = game.forfeit("b")
    assert [k for k in kinds(events) if k != "watch"] == ["forfeit", "round_end"]
    assert kinds(game.forfeit("b")) == ["not_playing"]


def test_leave_during_round_ends_it():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    assert "round_end" in kinds(game.leave("b"))
    assert set(game.user) == {"a"}


def test_leave_in_lobby_starts_round_if_rest_ready():
    game = new_game()
    game.start("a")
    assert "start" in kinds(game.leave("b"))
    assert game.on


def test_rank_counts_only_valid_guesses():
    game = new_game()
    start_round(game)
    game.guess("a", "11")
    game.guess("a", "5678")
    game.guess("a", ANS)
    row = next(r for r in game.rank.rows() if r["order"] == 1)
    assert row["guesses"] == 2


def test_rejoin_after_forfeit_keeps_number():
    game = new_game()
    start_round(game)
    number = game.user["b"]
    game.forfeit("b")
    events = game.rejoin("b")
    assert kinds(events, to="b")[0] == "rejoin"
    assert events[0].info["number"] == number
    assert "b" in game.playing
    assert kinds(game.rejoin("b"), to="b") == ["cannot_rejoin"]


def test_rejoin_needs_running_round():
    game = new_game()
    assert kinds(game.rejoin("a")) == ["cannot_rejoin"]


def test_stop_sends_everyone_back_to_lobby():
    game = new_game()
    start_round(game)
    events = game.stop()
    assert "stopped" in kinds(events, to=ALL)
    assert not game.on and not game.playing
    assert game.stop() == []
    assert "start" in kinds(start_round(game))


def test_watch_shows_history_after_finishing():
    game = new_game()
    start_round(game)
    assert kinds(game.watch("a", 2)) == ["cannot_watch"]
    game.guess("a", ANS)
    game.guess("b", "5678")
    events = game.watch("a", game.user["b"])
    assert events[0].kind == "watch"
    assert [row["guess"] for row in events[0].info["history"]] == ["5678"]
    update = [e for e in game.guess("b", "5679") if e.kind == "watch" and e.to == "a"]
    assert [row["guess"] for row in update[0].info["history"]] == ["5679", "5678"]


def test_watch_zero_hides_history():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    game.guess("b", "5678")
    game.watch("a", game.user["b"])
    events = game.watch("a", 0)
    assert events[0].info["number"] == 0 and events[0].info["history"] == []
