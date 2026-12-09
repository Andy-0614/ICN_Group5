import threading
from collections.abc import Callable

from client_side.client_connection import last_target, remember_target
from client_side.connect_target import Connection, open_connection
from game.client_state import ClientState


class ClientSession:
    def __init__(self, on_log: Callable[[str], None],
                 on_change: Callable[[ClientState], None] = lambda _: None) -> None:
        self.on_log = on_log
        self.on_change = on_change
        self.state = ClientState()
        self.connection: Connection | None = None
        self.default_target = last_target()
        self.lock = threading.RLock()
        self.version = 0

    def connect(self, target: str) -> bool:
        target = target.strip()
        try:
            connection = open_connection(target, self.on_log)
        except ValueError:
            self._notice("bad_target", {})
            return False
        connection.on_event = lambda kind, info: self._on_event(connection, kind, info)
        connection.on_closed = lambda: self._on_closed(connection)
        with self.lock:
            self.close()
            self.connection = connection
            self.state.reset(target)
            self._notice("connecting", {"target": target})
        try:
            connection.connect()
        except ConnectionError:
            with self.lock:
                self.connection = None
                self._notice("connect_error", {"target": target})
            return False
        self.default_target = target
        remember_target(target)
        return True

    def send(self, text: str) -> bool:
        connection = self.connection
        return connection is not None and connection.send(text)

    def close(self) -> None:
        with self.lock:
            if self.connection is not None:
                self.connection.close()
                self.connection = None

    def _on_event(self, connection: Connection, kind: str, info: dict) -> None:
        with self.lock:
            if connection is not self.connection:
                return
            if kind == "kicked":
                connection.quitting.set()
            self.state.apply(kind, info)
            self.version += 1
            self.on_change(self.state)

    def _on_closed(self, connection: Connection) -> None:
        with self.lock:
            if connection is not self.connection:
                return
            self.state.closed = True
            if not connection.quitting.is_set():
                self.state.apply("disconnected", {})
            self.version += 1
            self.on_change(self.state)

    def _notice(self, kind: str, info: dict) -> None:
        with self.lock:
            self.state.apply(kind, info)
            self.version += 1
            self.on_change(self.state)
