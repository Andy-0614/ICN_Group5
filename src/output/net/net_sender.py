import queue
import threading
import time
from collections.abc import Callable

from interface.messages import render_kind
from interface.protocol import QUIET_KINDS, encode
from interface.types import Addr, Channel
from output import terminal_log

STOP = None
FLUSH_TIMEOUT_SECONDS = 2


# 送出後通知 owner 等了多久（秒）與送了幾 bytes 給延遲量測用
SentHook = Callable[[str, float, int], None]


class Outbox:
    def __init__(self, server: Addr, conn: Channel, addr: Addr, owner: str = "", pingable: bool = False,
                 on_sent: SentHook | None = None, overhead: int = 0) -> None:
        self.server = server
        self.conn = conn
        self.addr = addr
        self.owner = owner
        self.pingable = pingable
        self.on_sent = on_sent
        self.overhead = overhead
        self.items: queue.Queue[tuple[float, str, dict] | None] = queue.Queue()
        self.thread = threading.Thread(target=self._drain, daemon=True)
        self.thread.start()

    def put(self, kind: str, info: dict) -> None:
        self.items.put((time.perf_counter(), kind, info))

    def close(self) -> None:
        self.items.put(STOP)

    def flush(self) -> None:
        self.thread.join(FLUSH_TIMEOUT_SECONDS)

    def _drain(self) -> None:
        while (item := self.items.get()) is not STOP:
            queued_at, kind, info = item
            waited = time.perf_counter() - queued_at
            size = send_event(self.conn, self.server, self.addr, kind, info)
            if size and self.on_sent is not None:
                self.on_sent(self.owner, waited, size + self.overhead)


class NetSender:
    def __init__(self, server: Addr, on_sent: SentHook | None = None, overhead: int = 0) -> None:
        self.server = server
        self.on_sent = on_sent
        self.overhead = overhead
        self.conns: dict[str, Outbox] = {}

    # pingable 是真的 socket 連線 才會被 ping 量延遲
    def add(self, digest: str, conn: Channel, addr: Addr, pingable: bool = False) -> None:
        self.conns[digest] = Outbox(self.server, conn, addr, digest, pingable, self.on_sent, self.overhead)

    def pingable_digests(self) -> list[str]:
        return [digest for digest, outbox in list(self.conns.items()) if outbox.pingable]

    def channel(self, digest: str) -> Channel | None:
        outbox = self.conns.get(digest)
        return None if outbox is None else outbox.conn

    def rebind(self, digest: str, new_digest: str) -> None:
        outbox = self.conns[new_digest] = self.conns.pop(digest)
        outbox.owner = new_digest

    def remove(self, digest: str) -> Outbox | None:
        outbox = self.conns.pop(digest, None)
        if outbox is not None:
            outbox.close()
        return outbox

    # 傳送給指定的使用者
    def send(self, digest: str, kind: str, info: dict | None = None) -> None:
        if digest in self.conns:
            self.conns[digest].put(kind, info or {})

    # 送給所有連線中的使用者
    def broadcast(self, kind: str, info: dict | None = None) -> None:
        for digest in list(self.conns):
            self.send(digest, kind, info)


# 回傳送出的 bytes 數 失敗回傳 0
def send_event(conn: Channel, server: Addr, client: Addr, kind: str, info: dict) -> int:
    text = encode(kind, info)
    try:
        conn.send_message(text)
    except OSError:
        return 0
    if kind not in QUIET_KINDS:
        terminal_log.log_send("server", server, "client", client, render_kind(kind, info))
    return len(text.encode("utf-8"))
