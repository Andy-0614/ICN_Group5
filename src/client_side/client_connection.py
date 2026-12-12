import random
import threading
from collections.abc import Callable

from env.config_file import load_json, update_json
from input.net.receive_loop import recv_loop
from interface.messages import render_kind
from interface.protocol import decode
from interface.types import Addr
from mysocket import MySocket, winsock
from mysocket.s00_constants import INADDR_ANY
from mysocket.s11_resolve import resolve_ipv4
from output.terminal_log import fmt_recv, fmt_send

# client 綁定的 port 範圍 讓 log 看得到自己的 port
CLIENT_PORTS = (50000, 60000)


def parse_target(text: str) -> Addr:
    host, _, port = text.strip().rpartition(":")
    if not host or not port.isdigit():
        raise ValueError(f"bad target: {text}")
    return host, int(port)


def last_target() -> str:
    config = load_json()
    return str(config.get("last_target") or f"127.0.0.1:{config['port']}")


def remember_target(target: str) -> None:
    update_json({"last_target": target})


def saved_name() -> str:
    return str(load_json().get("name") or "")


def remember_name(name: str) -> None:
    update_json({"name": name})


class ClientConnection:
    def __init__(self, server: Addr,
                 on_log: Callable[[str], None] = lambda _: None,
                 on_event: Callable[[str, dict], None] = lambda *_: None,
                 on_closed: Callable[[], None] = lambda: None) -> None:
        self.server = server
        self.on_log = on_log
        self.on_event = on_event
        self.on_closed = on_closed
        self.me: Addr = (INADDR_ANY, 0)
        self.sock: MySocket | None = None
        self.closed = threading.Event()
        self.quitting = threading.Event()
        self._winsock = winsock()

    def connect(self) -> None:
        self._winsock.__enter__()
        try:
            ip = resolve_ipv4(self.server[0])
        except OSError as error:
            self._winsock.__exit__(None, None, None)
            raise ConnectionError(f"cannot resolve {self.server[0]}") from error
        while True:
            sock = MySocket()
            me = (INADDR_ANY, random.randint(*CLIENT_PORTS))
            try:
                sock.bind(*me)
            except OSError:
                sock.close()
                continue
            try:
                sock.connect(ip, self.server[1])
            except OSError as error:
                sock.close()
                self._winsock.__exit__(None, None, None)
                raise ConnectionError(f"cannot connect to {self.server[0]}:{self.server[1]}") from error
            self.sock, self.me = sock, me
            break
        threading.Thread(target=self._receive, daemon=True).start()

    def _handle(self, text: str) -> None:
        kind, info = decode(text)
        self.on_log(fmt_recv("client", self.me, "server", self.server, render_kind(kind, info)))
        self.on_event(kind, info)

    def _receive(self) -> None:
        recv_loop(self.sock, self._handle)
        self.closed.set()
        self.on_closed()

    def send(self, text: str) -> bool:
        if self.closed.is_set() or self.sock is None:
            return False
        text = text.strip()
        if not text:
            return True
        is_quit = text.lower() == "q"
        if is_quit:
            self.quitting.set()
        try:
            self.sock.send_message(text)
        except OSError:
            return False
        self.on_log(fmt_send("client", self.me, "server", self.server, text))
        if is_quit:
            self.closed.wait(2)
            return False
        return True

    def close(self) -> None:
        if self.sock is not None:
            self.sock.close()
            self.sock = None
            self._winsock.__exit__(None, None, None)
