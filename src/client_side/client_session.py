import threading
import time
from collections.abc import Callable

from client_side.client_connection import last_target, remember_name, remember_target, saved_name
from client_side.connect_target import Connection, open_connection
from game.client_state import ClientState
from game.names import NAME_COMMAND
from game.reconnect import RESUME_COMMAND

RETRY_SECONDS = 1


class ClientSession:
    def __init__(self, on_log: Callable[[str], None],
                 on_change: Callable[[ClientState], None] = lambda _: None) -> None:
        self.on_log = on_log
        self.on_change = on_change
        self.state = ClientState()
        self.connection: Connection | None = None
        self.default_target = last_target()
        self.target = ""
        self.lock = threading.RLock()
        self.version = 0
        # server 給的重連憑證與保留秒數 有 token 的連線斷掉時會自動重連
        self.token = ""
        self.grace = 0.0
        self.generation = 0
        self.reconnect_until = 0.0

    def connect(self, target: str) -> bool:
        target = target.strip()
        try:
            connection = self._open(target)
        except ValueError:
            self._notice("bad_target", {})
            return False
        with self.lock:
            self.close()
            self.connection = connection
            self.token = ""
            self.state.reset(target)
            self._notice("connecting", {"target": target})
        try:
            connection.connect()
        except ConnectionError:
            with self.lock:
                if self.connection is connection:
                    self.connection = None
                self._notice("connect_error", {"target": target})
            return False
        self.target = self.default_target = target
        remember_target(target)
        self._send_saved_name(connection)
        return True

    # 重連中送出的指令會被丟掉 只提醒還在重連 不讓 CLI 因此結束
    def send(self, text: str) -> bool:
        if self.reconnecting:
            self._notice("reconnecting", {"seconds": self._seconds_left()})
            return True
        connection = self.connection
        return connection is not None and connection.send(text)

    def close(self) -> None:
        with self.lock:
            self.generation += 1
            self.reconnect_until = 0.0
            if self.connection is not None:
                self.connection.close()
                self.connection = None

    @property
    def reconnecting(self) -> bool:
        return time.monotonic() < self.reconnect_until

    def _open(self, target: str) -> Connection:
        connection = open_connection(target, self.on_log)
        connection.on_event = lambda kind, info: self._on_event(connection, kind, info)
        connection.on_closed = lambda: self._on_closed(connection)
        return connection

    def _send_saved_name(self, connection: Connection) -> None:
        name = saved_name()
        if name:
            connection.send(f"{NAME_COMMAND} {name}")

    def _on_event(self, connection: Connection, kind: str, info: dict) -> None:
        with self.lock:
            if connection is not self.connection:
                return
            if "token" in info:
                self.token = str(info["token"])
            if "grace" in info:
                self.grace = float(info["grace"])
            self.state.apply(kind, info)
            self.version += 1
            self.on_change(self.state)
        if kind == "named":
            remember_name(str(info["name"]))
        elif kind == "resume_failed":
            self._send_saved_name(connection)

    def _on_closed(self, connection: Connection) -> None:
        with self.lock:
            if connection is not self.connection:
                return
            lost = not connection.quitting.is_set() and self.state.notice_kind not in ("kicked", "mode_changed")
            if lost and self.token and self.grace > 0:
                self.connection = None
                self.reconnect_until = time.monotonic() + self.grace
                self._notice("reconnecting", {"seconds": self._seconds_left()})
                threading.Thread(target=self._reconnect, args=(self.generation, self.token), daemon=True).start()
                return
            self._mark_closed(lost)

    # 每秒試一次 連上就用舊的 token 接回位置 時間到還連不上才算斷線
    def _reconnect(self, generation: int, token: str) -> None:
        while self.reconnecting:
            with self.lock:
                if generation != self.generation:
                    return
                connection = self.connection = self._open(self.target)
            try:
                connection.connect()
            except ConnectionError:
                with self.lock:
                    if self.connection is connection:
                        self.connection = None
                time.sleep(RETRY_SECONDS)
                continue
            with self.lock:
                if generation == self.generation:
                    self.reconnect_until = 0.0
            connection.send(f"{RESUME_COMMAND} {token}")
            return
        with self.lock:
            if generation == self.generation:
                self._mark_closed(lost=True)

    def _mark_closed(self, lost: bool) -> None:
        self.state.closed = True
        if lost:
            self.state.apply("disconnected", {})
        self.version += 1
        self.on_change(self.state)

    def _seconds_left(self) -> int:
        return max(0, round(self.reconnect_until - time.monotonic()))

    def _notice(self, kind: str, info: dict) -> None:
        with self.lock:
            self.state.apply(kind, info)
            self.version += 1
            self.on_change(self.state)
