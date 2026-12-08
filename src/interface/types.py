from dataclasses import dataclass, field
from typing import Protocol

Addr = tuple[str, int]


class Channel(Protocol):
    def send_message(self, text: str) -> None: ...

    def close(self) -> None: ...

ALL = "*"


@dataclass
class Event:
    to: str
    kind: str
    info: dict = field(default_factory=dict)
