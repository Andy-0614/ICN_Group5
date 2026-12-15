import threading
from collections.abc import Callable
from typing import Protocol

from client_side.client_connection import ClientConnection, parse_target, target_mode

URL_SCHEMES = ("http://", "https://")


class Connection(Protocol):
    on_event: Callable[[str, dict], None]
    on_closed: Callable[[], None]
    quitting: threading.Event

    def connect(self) -> None: ...

    def send(self, text: str) -> bool: ...

    def close(self) -> None: ...


def is_url(target: str) -> bool:
    return target.lower().startswith(URL_SCHEMES)


def open_connection(target: str, on_log: Callable[[str], None]) -> Connection:
    if is_url(target):
        from client_side.remote.http_connection import HttpConnection
        return HttpConnection(target, on_log=on_log)
    return ClientConnection(parse_target(target), mode=target_mode(target), on_log=on_log)
