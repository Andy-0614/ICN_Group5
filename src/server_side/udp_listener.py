"""UDP has no connections, so this turns each remote address into a virtual connection.
UDP 沒有連線，這裡把每個遠端地址包成一條虛擬連線，讓 server 的流程跟 TCP 一樣。"""

import queue
import threading
from collections.abc import Callable
from typing import Self

from interface.types import Addr
from mysocket import MySocket
from mysocket.s00_constants import MESSAGE_ENCODING

# First datagram of a client: it only announces the address, it is not a game command.
# client 的第一個資料報：只是報到，不是遊戲指令。
HELLO = "hello"


class UdpPeer:
    def __init__(self, listener: UdpListener, addr: Addr, idle: float) -> None:
        self.listener = listener
        self.addr = addr
        self.idle = idle
        self.inbox: queue.Queue[str | None] = queue.Queue()
        self.closed = threading.Event()

    def feed(self, text: str) -> None:
        self.inbox.put(text)

    def send_message(self, text: str) -> None:
        if self.closed.is_set():
            raise OSError("udp peer is closed")
        self.listener.sock.sendto(text.encode(MESSAGE_ENCODING), *self.addr)

    # Silent for too long counts as a lost connection, like a TCP reset.
    # 靜默太久就當作斷線，跟 TCP 被重設一樣。
    def recv_message(self) -> str:
        try:
            item = self.inbox.get(timeout=self.idle)
        except queue.Empty:
            raise ConnectionError("udp peer is silent") from None
        if item is None:
            raise ConnectionError("udp peer closed")
        return item

    def close(self) -> None:
        if self.closed.is_set():
            return
        self.closed.set()
        self.listener.forget(self)
        self.inbox.put(None)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class UdpListener:
    def __init__(self, sock: MySocket, on_connect: Callable[[UdpPeer, Addr], None], idle: float) -> None:
        self.sock = sock
        self.on_connect = on_connect
        self.idle = idle
        self.peers: dict[Addr, UdpPeer] = {}
        self.lock = threading.Lock()

    def forget(self, peer: UdpPeer) -> None:
        with self.lock:
            if self.peers.get(peer.addr) is peer:
                del self.peers[peer.addr]

    # Windows reports an earlier ICMP error as an error on the next recvfrom, so keep going unless the socket is closed.
    # Windows 會把先前的 ICMP 錯誤當成下一次 recvfrom 的錯誤，所以只要 socket 還開著就繼續收。
    def run(self) -> None:
        while self.sock.handle is not None:
            try:
                data, addr = self.sock.recvfrom()
            except OSError:
                continue
            self._dispatch(data.decode(MESSAGE_ENCODING, errors="replace"), addr)

    def _dispatch(self, text: str, addr: Addr) -> None:
        with self.lock:
            peer = self.peers.get(addr)
            created = peer is None
            if peer is None:
                peer = self.peers[addr] = UdpPeer(self, addr, self.idle)
        if created:
            threading.Thread(target=self.on_connect, args=(peer, addr), daemon=True).start()
        if text != HELLO:
            peer.feed(text)

    def close_all(self) -> None:
        with self.lock:
            peers = list(self.peers.values())
        for peer in peers:
            peer.close()
