import threading
from typing import TYPE_CHECKING

from game.client_state import ClientState
from interface.protocol import decode
from interface.types import Addr

if TYPE_CHECKING:
    from server_side.game_server import GameServer


class LocalPlayer:
    def __init__(self, server: "GameServer", addr: Addr) -> None:
        self.server = server
        self.addr = addr
        self.default_target = server.target
        self.state = ClientState(server=server.target)
        self.lock = threading.RLock()
        self.version = 0
        self.digest: str | None = None
        self.events: list[str] = []

    def connect(self, _target: str = "") -> bool:
        with self.lock:
            if self.digest is not None:
                return True
            self.state.reset(self.server.target)
        digest = self.server.attach(self, self.addr, self.close)
        with self.lock:
            self.digest = digest
        return digest is not None

    def send_message(self, text: str) -> None:
        kind, info = decode(text)
        with self.lock:
            self.events.append(text)
            self.state.apply(kind, info)
            self.version += 1

    def events_since(self, since: int) -> tuple[list[str], int]:
        with self.lock:
            return self.events[since:], len(self.events)

    def send(self, text: str) -> bool:
        digest = self.digest
        if digest is None:
            return False
        if self.server.on_message(digest, self.addr, text):
            return True
        self.close()
        return False

    def close(self) -> None:
        with self.lock:
            digest, self.digest = self.digest, None
            if digest is None:
                return
            self.state.closed = True
            self.version += 1
        self.server.detach(digest, self.addr)
