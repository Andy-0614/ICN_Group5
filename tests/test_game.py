import pytest

from game.game import MAX_LENGTH, Game
from interface.types import ALL

ANS = "1234"


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


# watch 事件是給旁觀的人看的更新 其他測試不關心 要看的測試自己查 events
def kinds(events, to=None):
    return [e.kind for e in events if e.kind != "watch" and (to is None or e.to == to)]


def new_game(players=("a", "b"), delay=0, clock=None):
    game = Game(len(ANS), make_ans=lambda _: ANS, guess_delay=delay, clock=clock or Clock())
    for p in players:
        game.join(p)
    return game


def start_round(game, players=("a", "b")):
    for p in players:
        game.enter(p)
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


def test_start_needs_enter_first():
    game = new_game()
    assert kinds(game.start("a")) == ["not_entered"]


def test_round_starts_only_when_everyone_is_ready():
    game = new_game()
    game.enter("a")
    game.enter("b")
    assert "start" not in kinds(game.start("a"))
    assert not game.on
    events = game.start("b")
    assert game.on and game.ans == ANS
    assert kinds(events).count("start") == 2
    assert {e.info["number"] for e in events if e.kind == "start"} == {1, 2}


def test_pressing_start_again_cancels_ready():
    game = new_game()
    game.enter("a")
    game.enter("b")
    game.start("a")
    assert kinds(game.start("a"), to="a") == ["unready"]
    assert "a" not in game.ready


def test_ready_during_round_is_busy():
    game = new_game(players=("a", "b", "c"))
    start_round(game)
    assert kinds(game.start("c")) == ["busy"]


def test_enter_during_round_joins_it_right_away():
    game = new_game(players=("a", "b", "c"))
    start_round(game)
    events = game.enter("c")
    assert [(e.to, e.kind) for e in events] == [(ALL, "player_joined"), ("c", "joined")]
    joined = events[-1].info
    assert joined["number"] == 3 and joined["total"] == 3 and joined["rejoin"] is False
    assert "c" in game.playing and game.total == 3
    assert game.guess("c", "1253")[0].kind == "result"


def test_late_joiner_keeps_the_round_going():
    game = new_game(players=("a", "b", "c"))
    start_round(game)
    game.enter("c")
    game.guess("a", ANS)
    assert "round_end" not in kinds(game.guess("b", ANS))
    events = game.guess("c", ANS)
    end = next(e for e in events if e.kind == "round_end")
    assert end.info["winners"] == 3 and end.info["total"] == 3


def test_forfeit_then_rejoin_keeps_number_and_guesses():
    game = new_game()
    start_round(game)
    game.guess("b", "5678")
    number = game.user["b"]
    game.forfeit("b")
    events = game.enter("b")
    joined = events[-1]
    assert joined.kind == "joined" and joined.info["rejoin"] is True
    assert game.user["b"] == number and game.total == 2
    row = next(r for r in game.rank.rows() if r["number"] == number)
    assert row["guesses"] == 1 and row["status"] == "playing"


def test_winner_cannot_rejoin_the_same_round():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    assert kinds(game.enter("a")) == ["already_won"]


def test_enter_while_playing_is_a_no_op():
    game = new_game()
    start_round(game)
    assert kinds(game.enter("a")) == ["already_playing"]
    assert game.total == 2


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
    assert kinds(events) == ["result", "win", "someone_won"]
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
    assert kinds(events) == ["forfeit", "round_end", "leaderboard"]
    assert kinds(game.forfeit("b")) == ["not_playing"]


def test_leave_during_round_ends_it():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    assert "round_end" in kinds(game.leave("b"))
    assert set(game.user) == {"a"}


def test_leave_in_lobby_starts_round_if_rest_ready():
    game = new_game()
    game.enter("a")
    game.enter("b")
    game.start("a")
    assert "start" in kinds(game.leave("b"))
    assert game.on


def test_round_does_not_wait_for_players_who_did_not_enter():
    game = new_game(players=("a", "b", "c"))
    start_round(game, players=("a", "b"))
    assert game.on and game.total == 2
    assert game.playing == {"a", "b"}
    assert kinds(game.guess("c", ANS)) == ["not_joined"]


def test_start_goes_only_to_entered_players_and_lobby_tells_everyone():
    game = new_game(players=("a", "b", "c"))
    game.enter("a")
    events = game.start("a")
    assert [e.to for e in events if e.kind == "start"] == ["a"]
    lobby = [e for e in events if e.kind == "lobby"][-1]
    assert lobby.to == ALL and lobby.info["on"] is True


def test_nobody_entered_means_no_round():
    game = new_game()
    assert game.leave("b") and not game.on


def test_numbers_restart_each_round_for_the_new_players():
    game = new_game(players=("a", "b", "c"))
    start_round(game, players=("a", "b"))
    game.guess("a", ANS)
    game.guess("b", ANS)
    start_round(game, players=("c",))
    assert game.user == {"a": 0, "b": 0, "c": 1}


def test_rank_counts_only_valid_guesses():
    game = new_game()
    start_round(game)
    game.guess("a", "11")
    game.guess("a", "5678")
    game.guess("a", ANS)
    row = next(r for r in game.rank.rows() if r["order"] == 1)
    assert row["guesses"] == 2


def test_force_end_reveals_answer_and_marks_unfinished():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    events = game.force_end()
    assert [(e.to, e.kind) for e in events if e.kind != "watch"] == [(ALL, "round_stopped"), (ALL, "leaderboard")]
    assert events[0].info == {"winners": 1, "ans": ANS, "total": 2}
    assert not game.on and not game.playing
    assert [row["status"] for row in game.rank.rows()] == ["won", "unfinished"]


def test_force_end_without_round_does_nothing():
    assert new_game().force_end() == []


def test_players_lists_everyone_with_status():
    game = new_game(players=("a", "b", "c", "d"))
    start_round(game, players=("a", "b", "c"))
    game.guess("a", ANS)
    game.forfeit("b")
    statuses = {p["id"]: p["status"] for p in game.players()}
    assert statuses == {"a": "won", "b": "forfeit", "c": "playing", "d": "lobby"}


def test_rename_and_duplicate_name():
    game = new_game()
    assert [(e.kind, e.info) for e in game.rename("a", "Andy")] == [("named", {"name": "Andy"})]
    assert kinds(game.rename("b", "andy")) == ["name_taken"]
    assert kinds(game.rename("a", "ANDY")) == ["named"]


def test_clearing_and_leaving_free_the_name():
    game = new_game()
    game.rename("a", "Andy")
    game.rename("a", "")
    assert kinds(game.rename("b", "Andy")) == ["named"]
    game.leave("b")
    assert kinds(game.rename("a", "Andy")) == ["named"]


def test_players_in_this_round_cannot_rename_but_spectators_can():
    game = new_game(players=("a", "b", "c"))
    start_round(game)
    assert kinds(game.rename("a", "Andy")) == ["name_locked"]
    game.forfeit("b")
    assert kinds(game.rename("b", "Bob")) == ["name_locked"]
    assert kinds(game.rename("c", "Cat")) == ["named"]
    game.force_end()
    assert kinds(game.rename("a", "Andy")) == ["named"]


def test_names_show_up_in_rank_win_and_players():
    game = new_game(players=("a", "b", "c"))
    game.rename("a", "Andy")
    game.rename("c", "Cat")
    start_round(game)
    game.enter("c")
    won = next(e for e in game.guess("a", ANS) if e.kind == "someone_won")
    assert won.info["name"] == "Andy" and won.info["first_name"] == "Andy"
    names = {row["number"]: row["name"] for row in game.rank.rows()}
    assert names == {1: "Andy", 2: "", 3: "Cat"}
    assert [p["name"] for p in game.players()] == ["Andy", "", "Cat"]


def test_dropping_in_the_lobby_cancels_ready_and_may_start_the_round():
    game = new_game(players=("a", "b", "c"))
    for p in ("a", "b", "c"):
        game.enter(p)
    game.start("a")
    game.start("b")
    events = game.suspend("c")
    assert "start" in kinds(events) and game.on
    assert "c" not in game.playing and game.players()[2]["status"] == "offline"


def test_dropping_mid_round_keeps_the_seat():
    game = new_game()
    start_round(game)
    game.guess("a", "5678")
    assert game.suspend("a")[:0] == [] and "a" in game.playing
    assert game.suspend("a") == []
    resumed = game.restore("a")[0]
    assert resumed.kind == "resumed" and resumed.to == "a"
    assert resumed.info["number"] == 1 and resumed.info["on"] and not resumed.info["won"]
    assert game.restore("a") == []


def test_round_that_ended_while_offline_is_not_restored():
    game = new_game()
    start_round(game)
    game.suspend("a")
    game.guess("b", ANS)
    assert game.on
    game.force_end()
    assert game.restore("a")[0].info["number"] == 0


def test_leaving_clears_the_offline_mark():
    game = new_game()
    game.suspend("a")
    game.leave("a")
    assert "a" not in game.offline and game.restore("a") == []


def watch_events(events, to):
    return [e for e in events if e.kind == "watch" and e.to == to]


def test_watch_shows_history_after_finishing():
    game = new_game()
    start_round(game)
    assert kinds(game.watch("a", 2)) == ["cannot_watch"]
    game.guess("a", ANS)
    game.guess("b", "5678")
    events = game.watch("a", game.user["b"])
    assert events[0].kind == "watch"
    assert [row["guess"] for row in events[0].info["history"]] == ["5678"]
    update = watch_events(game.guess("b", "5679"), "a")
    assert [row["guess"] for row in update[0].info["history"]] == ["5679", "5678"]


def test_watch_zero_hides_history():
    game = new_game()
    start_round(game)
    game.guess("a", ANS)
    game.guess("b", "5678")
    game.watch("a", game.user["b"])
    events = game.watch("a", 0)
    assert events[0].info["number"] == 0 and events[0].info["history"] == []


def test_everyone_can_watch_after_the_round_ends():
    game = new_game()
    start_round(game)
    game.guess("a", "5678")
    events = game.force_end()
    assert {e.to for e in watch_events(events, "a") + watch_events(events, "b")} == {"a", "b"}
    assert [row["guess"] for row in game.watch("b", game.user["a"])[0].info["history"]] == ["5678"]


def test_lobby_player_who_did_not_enter_can_watch_a_running_round():
    game = new_game(players=("a", "b", "c"))
    game.enter("a")
    game.enter("b")
    game.start("a")
    events = game.start("b")
    assert game.on and "c" not in game.playing
    assert watch_events(events, "c")
    game.guess("a", "5678")
    assert [row["guess"] for row in game.watch("c", game.user["a"])[0].info["history"]] == ["5678"]


def test_joining_the_running_round_stops_watching():
    game = new_game(players=("a", "b", "c"))
    game.enter("a")
    game.enter("b")
    game.start("a")
    game.start("b")
    assert "c" in game.watching
    game.enter("c")
    assert "c" not in game.watching and "c" in game.playing
