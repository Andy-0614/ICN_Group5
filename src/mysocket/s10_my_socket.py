import threading
from collections.abc import Generator
from contextlib import contextmanager
from typing import Self

from .s00_constants import (
    AF_INET,
    IPPROTO_TCP,
    IPPROTO_UDP,
    MAX_DATAGRAM_SIZE,
    MESSAGE_ENCODING,
    RECV_BUFFER_SIZE,
    SOCK_DGRAM,
    SOCK_STREAM,
    SOMAXCONN,
)
from .s01_wsa_startup import wsa_cleanup, wsa_startup
from .s02_socket_handle import socket_close, socket_create, socket_shutdown
from .s05_bind import set_exclusive_addr_use, socket_bind
from .s06_listen import socket_listen
from .s07_accept import socket_accept
from .s08_connect import socket_connect
from .s13_datagram import set_recv_timeout, socket_recvfrom, socket_sendto
from .s09_send_recv import recv_exact, recv_message, send_all, send_message, socket_recv


# ---- WSAStartup / WSACleanup 包成 with 用 finally 因為出錯也要 cleanup ----
@contextmanager
def winsock() -> Generator[None]:
    wsa_startup()
    try:
        yield
    finally:
        wsa_cleanup()


# ---- s02 ~ s09 包成 class 因為把 handle 存在物件裡 不用到處傳 ----
class MySocket:

    # handle 可以從外面帶進來 因為 accept 拿到的 client 已經有 handle
    # udp=True 用資料報 因為 UDP 的一個資料報就是一則訊息 不用長度欄位
    def __init__(self, handle: int | None = None, udp: bool = False) -> None:
        self.udp = udp
        if handle is None:
            handle = socket_create(AF_INET, SOCK_DGRAM, IPPROTO_UDP) if udp else socket_create(AF_INET, SOCK_STREAM, IPPROTO_TCP)
        self.handle: int | None = handle
        self._close_lock = threading.Lock()

    # 檢查 handle 還在 因為 close 之後 handle 是 None
    def _require_open(self) -> int:
        if self.handle is None:
            raise OSError("socket is closed")
        return self.handle

    # 先設獨佔再 bind 因為 setsockopt 要在 bind 之前
    def bind(self, ip: str, port: int, exclusive: bool = True) -> None:
        handle = self._require_open()
        if exclusive:
            set_exclusive_addr_use(handle)
        socket_bind(handle, ip, port)

    def listen(self, backlog: int = SOMAXCONN) -> None:
        socket_listen(self._require_open(), backlog)

    # client 也包成 MySocket 因為收送用法要一樣
    def accept(self) -> tuple[MySocket, tuple[str, int]]:
        client, addr = socket_accept(self._require_open())
        return MySocket(client), addr

    def connect(self, ip: str, port: int) -> None:
        socket_connect(self._require_open(), ip, port)

    def send_all(self, data: bytes) -> None:
        send_all(self._require_open(), data)

    def recv(self, size: int = RECV_BUFFER_SIZE) -> bytes:
        return socket_recv(self._require_open(), size)

    def recv_exact(self, size: int) -> bytes:
        return recv_exact(self._require_open(), size)

    # UDP 沒有連線 server 用 sendto / recvfrom 指定對方
    def sendto(self, data: bytes, ip: str, port: int) -> int:
        return socket_sendto(self._require_open(), data, ip, port)

    def recvfrom(self, size: int = MAX_DATAGRAM_SIZE) -> tuple[bytes, tuple[str, int]]:
        return socket_recvfrom(self._require_open(), size)

    def set_recv_timeout(self, milliseconds: int) -> None:
        set_recv_timeout(self._require_open(), milliseconds)

    # 遊戲用這組 因為每次猜測跟回覆都是一則訊息
    def send_message(self, text: str) -> None:
        if self.udp:
            data = text.encode(MESSAGE_ENCODING)
            if len(data) > MAX_DATAGRAM_SIZE:
                raise OSError(f"datagram too large: {len(data)} bytes")
            send_all(self._require_open(), data)
            return
        send_message(self._require_open(), text)

    def recv_message(self) -> str:
        if self.udp:
            return socket_recv(self._require_open(), MAX_DATAGRAM_SIZE).decode(MESSAGE_ENCODING)
        return recv_message(self._require_open())

    # 先通知對方不再收送 再關掉 因為 Windows 只有 close 才會讓卡在 recv 的 thread 結束
    def drop(self) -> None:
        handle = self.handle
        if handle is not None:
            try:
                socket_shutdown(handle)
            except OSError:
                pass
        self.close()

    # 關完設成 None 因為同一個 handle 只能關一次 用 lock 因為可能兩個 thread 同時關
    def close(self) -> None:
        with self._close_lock:
            handle, self.handle = self.handle, None
        if handle is not None:
            socket_close(handle)

    # 支援 with 因為離開區塊要自動 close
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"MySocket(handle={self.handle})"
