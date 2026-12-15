"""TCP / UDP mode, ICN_config.json and the nodal delay numbers.
TCP / UDP 模式、ICN_config.json 與節點延遲數字的測試。"""

import json
import random
import threading
import time

import pytest

from client_side.client_connection import ClientConnection, split_mode
from env.net_config import DEFAULTS, TCP, UDP, load_net_config, parse_mode
from game.net_delay import Delay, DelayBoard, transmission_ms
from interface.protocol import encode_pong, parse_pong
from mysocket import winsock
from server_side.game_server import GameServer

LOOPBACK = "127.0.0.1"
PORT_RANGE = (40000, 49000)


def wait_for(condition, timeout=3):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_parse_mode():
    assert parse_mode("udp") == UDP and parse_mode(" Tcp ") == TCP
    assert parse_mode("ftp") is None and parse_mode(None) is None


def test_net_config_falls_back_to_defaults(tmp_path):
    file = tmp_path / "ICN_config.json"
    assert load_net_config(file)["mode"] == TCP
    file.write_text(json.dumps({"ch3_p2_udp": True, "extra": 1}))
    config = load_net_config(file)
    assert config["mode"] == UDP
    assert set(config) == set(DEFAULTS)
    file.write_text("not json")
    assert load_net_config(file) == DEFAULTS


def test_split_mode():
    assert split_mode("udp://1.2.3.4:2026") == (UDP, "1.2.3.4:2026")
    assert split_mode("1.2.3.4:2026") == (None, "1.2.3.4:2026")
    with pytest.raises(ValueError):
        split_mode("ftp://1.2.3.4:2026")


def test_pong_round_trip():
    assert parse_pong(encode_pong(7)) == 7
    assert parse_pong("pong") is None and parse_pong("1234") is None


def test_delay_text_adds_up():
    delay = Delay(dproc=0.0123, dqueue=0.0036, dtrans=0.0081, dprop=0.1204)
    parts = delay.rounded()
    assert parts["ch1_p56_dtotal"] == round(parts["ch1_p55_dproc"] + parts["ch1_p55_dqueue"]
                                          + parts["ch1_p56_dtrans"] + parts["ch1_p56_dprop"], 3)


def test_transmission_delay_is_bits_over_rate():
    assert transmission_ms(125, 1) == pytest.approx(1.0)


def test_pong_turns_into_half_the_rtt():
    now = [10.0]
    board = DelayBoard(100, clock=lambda: now[0])
    number = board.ping_sent("a")
    now[0] += 0.02
    assert board.pong("a", number)
    assert board.view("a")["ch1_p56_dprop"] == pytest.approx(10.0)
    assert not board.pong("a", number)
    board.forget("a")
    assert board.view("a") is None


@pytest.fixture
def running():
    started = []

    def start(mode):
        winsock().__enter__()
        server = GameServer()
        server.mode = mode
        while True:
            server.addr = (LOOPBACK, random.randint(*PORT_RANGE))
            try:
                server._open_listener()
                break
            except OSError:
                continue
        server.out.overhead = server._overhead()
        started.append(server)
        return server

    yield start
    for server in started:
        server._close_listener()


def connect(server, mode):
    events = []
    client = ClientConnection(server.addr, mode=mode, on_event=lambda kind, info: events.append(kind))
    client.connect()
    return client, events


@pytest.mark.parametrize("mode", [TCP, UDP])
def test_client_plays_and_server_measures_delay(running, mode):
    server = running(mode)
    client, events = connect(server, mode)
    try:
        assert wait_for(lambda: "welcome" in events)
        assert client.send("j")
        assert wait_for(lambda: "entered" in events)
        server.ping_all()
        digest = next(iter(server.game.user))
        assert wait_for(lambda: (server.delays.view(digest) or {}).get("ch1_p56_dprop", 0) > 0)
        view = server.snapshot()["players"][0]["delay"]
        parts = ("ch1_p55_dproc", "ch1_p55_dqueue", "ch1_p56_dtrans", "ch1_p56_dprop")
        assert view["ch1_p56_dtotal"] == pytest.approx(sum(view[key] for key in parts), abs=0.002)
        assert view["ch3_p90_timeout"] >= view["ch3_p90_estimated_rtt"] > 0
        assert server.snapshot()["net"]["mode"] == mode
    finally:
        client.close()


def test_quit_ends_a_udp_client(running):
    server = running(UDP)
    client, events = connect(server, UDP)
    assert wait_for(lambda: "welcome" in events)
    client.send("q")
    assert client.closed.wait(2)
    assert wait_for(lambda: not server.game.user)
    client.close()


def test_udp_client_cannot_reach_a_tcp_server(running):
    server = running(TCP)
    client = ClientConnection(server.addr, mode=UDP)
    with pytest.raises(ConnectionError):
        client.connect()


def test_switching_mode_tells_players_and_accepts_the_new_protocol(running):
    server = running(TCP)
    client, events = connect(server, TCP)
    assert wait_for(lambda: "welcome" in events)
    assert server.set_mode("udp")
    assert server.mode == UDP and not server.set_mode("UDP") and not server.set_mode("ftp")
    assert wait_for(lambda: "mode_changed" in events)
    assert client.closed.wait(2)
    assert wait_for(lambda: not server.game.user)
    second, second_events = connect(server, UDP)
    try:
        assert wait_for(lambda: "welcome" in second_events)
    finally:
        second.close()
        client.close()


def test_everything_switched_off_shows_nothing(running):
    server = running(TCP)
    server.net["display"] = dict.fromkeys(server.net["display"], False)
    client, events = connect(server, TCP)
    try:
        assert wait_for(lambda: "welcome" in events)
        delay = server.snapshot()["players"][0]["delay"]
        assert delay is None or delay["items"] == []
    finally:
        client.close()


def test_panel_shows_two_numbers_and_hover_lists_the_rest():
    board = DelayBoard(1)
    board.record_proc("a", 0.001)
    view = board.view("a")
    assert [item["key"] for item in view["items"]] == ["ch1_p56_dtotal", "ch1_p67_loss"]
    assert [item["text"] for item in view["items"]] == ["1.00 ms", "0.0%"]
    lines = view["items"][0]["tip"].split("\n")
    assert lines[0] == "ch1_p56_dtotal = dproc + dqueue + dtrans + dprop = 1.000 + 0.000 + 0.000 + 0.000 = 1.000 ms"
    assert [line.split(" = ")[0] for line in lines[1:]] == [
        "ch1_p55_dproc", "ch1_p55_dqueue", "ch1_p56_dtrans", "ch1_p56_dprop",
        "ch3_p90_estimated_rtt", "ch3_p90_dev_rtt", "ch3_p90_timeout"]
    assert [line.split(" = ")[0] for line in view["items"][1]["tip"].split("\n")] == [
        "ch1_p67_loss", "ch1_p60_intensity", "ch1_p70_throughput"]


def test_display_switches_hide_variables():
    board = DelayBoard(1)
    board.record_proc("a", 0.001)
    show = {"ch1_p55_dproc", "ch1_p56_dtotal"}
    view = board.view("a", show)
    assert set(view) == show | {"items"}
    assert [item["key"] for item in view["items"]] == ["ch1_p56_dtotal"]
    assert view["items"][0]["tip"].count("\n") == 1
    assert board.view("a", set())["items"] == []


def test_net_config_display_defaults(tmp_path):
    file = tmp_path / "ICN_config.json"
    file.write_text(json.dumps({"ch1_p67_loss": False, "bogus": True}))
    display = load_net_config(file)["display"]
    assert display["ch1_p67_loss"] is False and display["ch1_p55_dproc"] is True and "bogus" not in display


def test_course_numbers_from_the_slides():
    now = [0.0]
    board = DelayBoard(1, clock=lambda: now[0])
    board.record_proc("a", 0.0)
    for _ in range(2):
        board.record_sent("a", 0.0, 12500)
    first = board.ping_sent("a")
    now[0] += 0.010
    board.pong("a", first)
    board.ping_sent("a")
    now[0] += 1
    view = board.view("a")
    assert view["ch3_p90_estimated_rtt"] == pytest.approx(10.0) and view["ch3_p90_dev_rtt"] == pytest.approx(5.0)
    assert view["ch3_p90_timeout"] == pytest.approx(30.0)
    assert view["ch1_p70_throughput"] == 20000 and view["ch1_p60_intensity"] == pytest.approx(0.02)
    board.ping_sent("a")
    assert board.view("a")["ch1_p67_loss"] == pytest.approx(33.3)
    assert "ch3_p90_timeout = EstimatedRTT + 4 * DevRTT = 10.00 + 4 * 5.00 = 30.00 ms" in view["items"][0]["tip"]
