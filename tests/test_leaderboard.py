import pytest

import server_side.game_server as game_server
from game.client_state import ClientState
from game.game import Game
from game.leaderboard import LOBBY_ROWS, Leaderboard
from game.rank import PlayerRecord
from input.confirm_guard import ConfirmGuard
from server_side.cli import cli_monitor

ANS = "1234"


def won(name, guesses, order=1):
    return PlayerRecord(number=order, name=name, guesses=guesses, order=order)


def lost(name, guesses=3):
    return PlayerRecord(number=9, name=name, guesses=guesses, unfinished=True)


def test_unnamed_players_are_not_recorded():
    board = Leaderboard()
    board.record_round([won("", 4), lost("")])
    assert board.rows() == []


def test_scores_add_up_and_names_ignore_case():
    board = Leaderboard()
    board.record_round([won("andy", 6), lost("Bob")])
    board.record_round([won("Andy", 4)])
    andy, bob = board.rows()
    assert andy == {"place": 1, "name": "Andy", "played": 2, "solved": 2, "average": 5.0, "best": 4}
    assert bob == {"place": 2, "name": "Bob", "played": 1, "solved": 0, "average": 0.0, "best": 0}


# A 猜對最多場排第一 C 與 D 平均一樣 比最佳成績 B 只猜對一場排最後
def test_ranking_order():
    board = Leaderboard()
    board.record_round([won("A", 9), won("B", 3), won("C", 4), won("D", 2)])
    board.record_round([won("A", 9), lost("B"), won("C", 6), won("D", 8)])
    board.record_round([won("A", 9)])
    assert [row["name"] for row in board.rows()] == ["A", "D", "C", "B"]


def test_save_and_load_round_trip():
    board = Leaderboard()
    board.record_round([won("Andy", 5), lost("Bob")])
    assert Leaderboard(board.to_dict()).rows() == board.rows()


def test_rows_are_limited():
    board = Leaderboard()
    board.record_round([won(f"p{i}", i + 1, order=i + 1) for i in range(LOBBY_ROWS + 3)])
    assert len(board.rows(LOBBY_ROWS)) == LOBBY_ROWS


def new_game():
    game = Game(len(ANS), make_ans=lambda _: ANS)
    for p in ("a", "b"):
        game.join(p)
    game.rename("a", "Andy")
    for p in ("a", "b"):
        game.enter(p)
    for p in ("a", "b"):
        game.start(p)
    return game


def test_round_end_updates_the_board_for_everyone():
    game = new_game()
    game.guess("a", ANS)
    events = game.force_end()
    board = next(e for e in events if e.kind == "leaderboard")
    assert board.to == "*"
    assert [row["name"] for row in board.info["rows"]] == ["Andy"]


def test_new_players_get_the_board_when_they_join():
    game = new_game()
    game.guess("a", ANS)
    game.force_end()
    events = game.join("c")
    assert [e.info["rows"][0]["name"] for e in events if e.kind == "leaderboard" and e.to == "c"] == ["Andy"]


def test_board_update_does_not_hide_the_notice():
    state = ClientState()
    state.apply("round_timeout", {"winners": 0, "ans": ANS, "total": 2})
    state.apply("leaderboard", {"rows": [{"place": 1, "name": "Andy"}]})
    assert state.notice_kind == "round_timeout" and state.leaderboard[0]["name"] == "Andy"


@pytest.fixture
def server(monkeypatch):
    saved = []
    monkeypatch.setattr(game_server, "load_stats", lambda: {"players": [
        {"name": "Andy", "played": 3, "solved": 2, "guesses": 10, "best": 4}]})
    monkeypatch.setattr(game_server, "save_stats", saved.append)
    server = game_server.GameServer()
    server.saved = saved
    return server


def test_server_loads_saves_and_clears_the_board(server):
    assert server.snapshot()["leaderboard"][0]["name"] == "Andy"
    guard = ConfirmGuard()
    cli_monitor.handle(server, guard, "clear")
    assert server.snapshot()["leaderboard"] and server.saved == []
    cli_monitor.handle(server, guard, "clear")
    assert server.snapshot()["leaderboard"] == [] and server.saved == [{"players": []}]
