import random
import threading
import time

import pytest

from input.net.receive_loop import recv_loop
from interface.protocol import decode, encode
from mysocket import MySocket, winsock
from mysocket.s00_constants import LENGTH_PREFIX_SIZE, MAX_MESSAGE_SIZE, NETWORK_BYTE_ORDER
from output.net.net_sender import NetSender
from server_side.game_server import GameServer

LOOPBACK = "127.0.0.1"
PORT_RANGE = (40000, 49000)


@pytest.fixture
def pair():
    with winsock():
        srv = MySocket()
        while True:
            port = random.randint(*PORT_RANGE)
            try:
                srv.bind(LOOPBACK, port)
                break
            except OSError:
                continue
        srv.listen()
        client = MySocket()
        client.connect(LOOPBACK, port)
        conn, _ = srv.accept()
        yield client, conn
        for sock in (client, conn, srv):
            sock.close()


def test_messages_keep_their_boundaries(pair):
    client, conn = pair
    texts = ["1234", "", "猜對了", "x" * 100_000]
    for text in texts:
        client.send_message(text)
    assert [conn.recv_message() for _ in texts] == texts


def test_oversized_length_is_rejected(pair):
    client, conn = pair
    client.send_all((MAX_MESSAGE_SIZE + 1).to_bytes(LENGTH_PREFIX_SIZE, NETWORK_BYTE_ORDER))
    with pytest.raises(ValueError):
        conn.recv_message()


def test_recv_loop_stops_on_bad_data(pair):
    client, conn = pair
    client.send_all(b"\x00\x00\x00\x02\xff\xfe")
    finished = threading.Event()
    threading.Thread(target=lambda: (recv_loop(conn, lambda _: None), finished.set()), daemon=True).start()
    assert finished.wait(2)


def test_recv_loop_stops_when_peer_closes(pair):
    client, conn = pair
    got = []
    client.send_message("j")
    client.close()
    recv_loop(conn, got.append)
    assert got == ["j"]


def test_protocol_round_trip():
    assert decode(encode("result", {"guess": "1234", "result": "1A2B"})) == (
        "result", {"guess": "1234", "result": "1A2B"})


class Recorder:
    def __init__(self, delay=0.0):
        self.delay = delay
        self.texts = []

    def send_message(self, text):
        time.sleep(self.delay)
        self.texts.append(text)


def wait_for(condition, timeout=2):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_sender_keeps_order_per_player():
    sender = NetSender((LOOPBACK, 0))
    channel = Recorder()
    sender.add("a", channel, (LOOPBACK, 1))
    for n in range(50):
        sender.send("a", "result", {"n": n})
    sender.remove("a").flush()
    assert [decode(t)[1]["n"] for t in channel.texts] == list(range(50))


def test_slow_player_does_not_block_others():
    sender = NetSender((LOOPBACK, 0))
    slow, fast = Recorder(delay=1), Recorder()
    sender.add("slow", slow, (LOOPBACK, 1))
    sender.add("fast", fast, (LOOPBACK, 2))
    started = time.monotonic()
    sender.broadcast("lobby", {})
    assert time.monotonic() - started < 0.5
    assert wait_for(lambda: fast.texts)
    assert not slow.texts


def test_remove_flushes_last_message():
    sender = NetSender((LOOPBACK, 0))
    channel = Recorder(delay=0.2)
    sender.add("a", channel, (LOOPBACK, 1))
    sender.send("a", "bye")
    sender.remove("a").flush()
    assert decode(channel.texts[-1])[0] == "bye"


def test_players_behind_same_ip_get_different_ids():
    server = GameServer()
    first = server.attach(Recorder(), (LOOPBACK, 50001), lambda: None)
    second = server.attach(Recorder(), (LOOPBACK, 50002), lambda: None)
    assert first and second and first != second
    assert len(server.game.user) == 2


def test_kick_all_sends_kicked_then_disconnects():
    server = GameServer()
    channel = Recorder()
    kicked = threading.Event()
    digest = server.attach(channel, (LOOPBACK, 50003), kicked.set)
    server.kick_all()
    assert kicked.wait(1)
    assert decode(channel.texts[-1])[0] == "kicked"
    server.detach(digest, (LOOPBACK, 50003))
    assert not server.kickers and not server.game.user


def test_drop_ends_blocked_recv(pair):
    _, conn = pair
    done = threading.Event()
    threading.Thread(target=lambda: (recv_loop(conn, lambda _: None), done.set()), daemon=True).start()
    time.sleep(0.1)
    conn.drop()
    assert done.wait(1)
