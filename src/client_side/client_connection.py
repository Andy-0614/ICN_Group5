import random
import threading
from collections.abc import Callable

from env.config_file import load_json, update_json
from env.net_config import TCP, UDP, load_net_config, parse_mode
from input.net.receive_loop import recv_loop
from interface.messages import render_kind
from interface.protocol import PING_KIND, UDP_IDLE_SECONDS, decode, encode_pong
from interface.types import Addr
from mysocket import MySocket, winsock
from mysocket.s00_constants import INADDR_ANY
from mysocket.s11_resolve import resolve_ipv4
from output.terminal_log import fmt_recv, fmt_send

# client 綁定的 port 範圍 讓 log 看得到自己的 port
CLIENT_PORTS = (50000, 60000)
# UDP 沒有連線 要等 server 回第一則訊息才算連上 之後靜默太久就當斷線
UDP_REPLY_MS = 3000
MS_PER_SECOND = 1000
# UDP 收到這些訊息表示 server 不會再送了 要自己結束收訊
UDP_END_KINDS = ("bye", "kicked", "mode_changed")
HELLO = "hello"
SCHEME_SEPARATOR = "://"


# 「udp://host:port」回傳 (UDP, "host:port") 沒寫協定就回傳 (None, 原文字)
def split_mode(text: str) -> tuple[str | None, str]:
    scheme, separator, rest = text.strip().partition(SCHEME_SEPARATOR)
    mode = parse_mode(scheme) if separator else None
    if separator and mode is None:
        raise ValueError(f"bad target: {text}")
    return (mode, rest) if separator else (None, text.strip())


def target_mode(text: str) -> str:
    return split_mode(text)[0] or load_net_config()["mode"]


def parse_target(text: str) -> Addr:
    host, _, port = split_mode(text)[1].rpartition(":")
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
    def __init__(self, server: Addr, mode: str = TCP,
                 on_log: Callable[[str], None] = lambda _: None,
                 on_event: Callable[[str, dict], None] = lambda *_: None,
                 on_closed: Callable[[], None] = lambda: None) -> None:
        self.server = server
        self.mode = mode
        self.on_log = on_log
        self.on_event = on_event
        self.on_closed = on_closed
        self.me: Addr = (INADDR_ANY, 0)
        self.sock: MySocket | None = None
        self.closed = threading.Event()
        self.quitting = threading.Event()
        self._winsock = winsock()
        self._send_lock = threading.Lock()

    def connect(self) -> None:
        self._winsock.__enter__()
        try:
            ip = resolve_ipv4(self.server[0])
        except OSError as error:
            self._winsock.__exit__(None, None, None)
            raise ConnectionError(f"cannot resolve {self.server[0]}") from error
        while True:
            sock = MySocket(udp=self.mode == UDP)
            me = (INADDR_ANY, random.randint(*CLIENT_PORTS))
            try:
                sock.bind(*me)
            except OSError:
                sock.close()
                continue
            try:
                sock.connect(ip, self.server[1])
                first = self._greet(sock) if self.mode == UDP else None
            except OSError as error:
                sock.close()
                self._winsock.__exit__(None, None, None)
                raise ConnectionError(f"cannot connect to {self.mode} {self.server[0]}:{self.server[1]}") from error
            self.sock, self.me = sock, me
            break
        if first is not None:
            self._handle(first)
        threading.Thread(target=self._receive, daemon=True).start()

    # UDP 先送 hello 讓 server 認得這個地址 再等第一則回覆 沒回就是 server 不是 UDP 模式或連不到
    def _greet(self, sock: MySocket) -> str:
        sock.set_recv_timeout(UDP_REPLY_MS)
        sock.send_message(HELLO)
        first = sock.recv_message()
        sock.set_recv_timeout(int(UDP_IDLE_SECONDS * MS_PER_SECOND))
        return first

    def _handle(self, text: str) -> bool:
        kind, info = decode(text)
        if kind == PING_KIND:
            self._pong(info)
            return True
        self.on_log(fmt_recv("client", self.me, "server", self.server, render_kind(kind, info)))
        self.on_event(kind, info)
        return not (self.mode == UDP and kind in UDP_END_KINDS)

    # 收到 ping 就回 pong server 用來量 RTT 也當 UDP 的心跳
    def _pong(self, info: dict) -> None:
        sock = self.sock
        if sock is None:
            return
        try:
            with self._send_lock:
                sock.send_message(encode_pong(int(info["n"])))
        except (OSError, KeyError, ValueError):
            pass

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
            with self._send_lock:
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
