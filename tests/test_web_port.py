import random

import pytest

from client_side.web import web_client
from interface.messages import EN, ZH
from mysocket import MySocket, winsock

LOOPBACK = "127.0.0.1"
PORT_RANGE = (40000, 49000)


def hold_random_port(holder: MySocket) -> int:
    while True:
        port = random.randint(*PORT_RANGE)
        try:
            holder.bind(LOOPBACK, port)
            return port
        except OSError:
            continue


@pytest.mark.parametrize(("lang", "words"), [(EN, "not available"), (ZH, "無法使用")])
def test_busy_port_shows_hint_before_opening_browser(lang, words, capsys, monkeypatch):
    monkeypatch.setattr(web_client.webbrowser, "open", lambda *_: pytest.fail("browser opened"))
    monkeypatch.setattr(web_client, "Flask", lambda *_, **__: pytest.fail("server started"))
    with winsock(), MySocket() as holder:
        port = hold_random_port(holder)
        holder.listen()
        web_client.run(lang, port)
    out = capsys.readouterr().out
    assert words in out and str(port) in out and "web 8080" in out


def test_port_is_free_again_after_release():
    with winsock(), MySocket() as holder:
        port = hold_random_port(holder)
        assert not web_client.port_free(port)
    assert web_client.port_free(port)
