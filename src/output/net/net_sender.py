import queue
import threading
from collections.abc import Callable

from interface.messages import render_kind
from interface.protocol import encode
from interface.types import Addr, Channel
from output import terminal_log

STOP = None
FLUSH_TIMEOUT_SECONDS = 2


class Outbox:
    def __init__(self, server: Addr, conn: Channel, addr: Addr) -> None:
        self.server = server
        self.conn = conn
        self.addr = addr
        self.items: queue.Queue[tuple[str, dict] | Callable[[], None] | None] = queue.Queue()
        self.thread = threading.Thread(target=self._drain, daemon=True)
        self.thread.start()

    def put(self, kind: str, info: dict) -> None:
        self.items.put((kind, info))

    # 前面排隊的訊息都送完後才執行 另開 thread 因為 callback 可能會關掉這個 outbox
    def then(self, callback: Callable[[], None]) -> None:
        self.items.put(callback)

    def close(self) -> None:
        self.items.put(STOP)

    def flush(self) -> None:
        self.thread.join(FLUSH_TIMEOUT_SECONDS)

    def _drain(self) -> None:
        while (item := self.items.get()) is not STOP:
            if callable(item):
                threading.Thread(target=item, daemon=True).start()
            else:
                send_event(self.conn, self.server, self.addr, *item)


class NetSender:
    def __init__(self, server: Addr) -> None:
        self.server = server
        self.conns: dict[str, Outbox] = {}

    def add(self, digest: str, conn: Channel, addr: Addr) -> None:
        self.conns[digest] = Outbox(self.server, conn, addr)

    def channel(self, digest: str) -> Channel | None:
        outbox = self.conns.get(digest)
        return None if outbox is None else outbox.conn

    def rebind(self, digest: str, new_digest: str) -> None:
        self.conns[new_digest] = self.conns.pop(digest)

    def remove(self, digest: str) -> Outbox | None:
        outbox = self.conns.pop(digest, None)
        if outbox is not None:
            outbox.close()
        return outbox

    # 傳送給指定的使用者
    def send(self, digest: str, kind: str, info: dict | None = None) -> None:
        if digest in self.conns:
            self.conns[digest].put(kind, info or {})

    def then(self, digest: str, callback: Callable[[], None]) -> None:
        if digest in self.conns:
            self.conns[digest].then(callback)

    # 送給所有連線中的使用者
    def broadcast(self, kind: str, info: dict | None = None) -> None:
        for digest in list(self.conns):
            self.send(digest, kind, info)


def send_event(conn: Channel, server: Addr, client: Addr, kind: str, info: dict) -> None:
    try:
        conn.send_message(encode(kind, info))
        terminal_log.log_send("server", server, "client", client, render_kind(kind, info))
    except OSError:
        pass
