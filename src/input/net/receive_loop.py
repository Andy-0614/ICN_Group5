import threading
from collections.abc import Callable

from interface.types import Addr
from mysocket import MySocket


def accept_loop(srv: MySocket, on_connect: Callable[[MySocket, Addr], None]) -> None:
    while True:
        try:
            conn, addr = srv.accept()
        except OSError:
            return
        threading.Thread(target=on_connect, args=(conn, addr), daemon=True).start()


def recv_loop(conn: MySocket, on_message: Callable[[str], bool | None]) -> None:
    try:
        while True:
            if on_message(conn.recv_message()) is False:
                return
    except (ConnectionError, OSError, ValueError):
        return
