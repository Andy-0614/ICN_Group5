from game.client_state import ClientState
from output.labels import header_labels


def test_lobby_line_counts_entered_and_ready_players():
    state = ClientState(entered_count=2, ready_count=1, connected_count=3)
    assert header_labels(state)["lobby"] == "已進入 2/3 人  已準備 1/2 人"


def test_lobby_line_during_a_round():
    state = ClientState(on=True, entered_count=0, ready_count=0, connected_count=3)
    assert header_labels(state)["lobby"] == "遊戲進行中"


def test_header_uses_the_name_when_there_is_one():
    assert header_labels(ClientState(number=3))["number"] == "3 號玩家"
    assert header_labels(ClientState(number=3, name="小明"))["number"] == "小明 · 3 號"
    assert header_labels(ClientState(name="小明"))["number"] == "小明"
    assert header_labels(ClientState(first=2, first_name="Andy"))["first"] == "第一個猜對 Andy"
    assert header_labels(ClientState(first=2))["first"] == "第一個猜對 2 號"
