from interface.messages import render_kind
from interface.protocol import encode
from interface.types import Addr, Channel
from output import terminal_log


class NetSender:
    def __init__(self, server: Addr) -> None:
        self.server = server
        self.conns: dict[str, tuple[Channel, Addr]] = {}

    def add(self, digest: str, conn: Channel, addr: Addr) -> None:
        self.conns[digest] = (conn, addr)

    def remove(self, digest: str) -> None:
        self.conns.pop(digest, None)

    # 傳送給指定的使用者
    def send(self, digest: str, kind: str, info: dict | None = None) -> None:
        if digest not in self.conns:
            return
        conn, addr = self.conns[digest]
        send_event(conn, self.server, addr, kind, info or {})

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
