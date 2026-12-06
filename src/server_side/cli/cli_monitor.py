import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from server_side.game_server import GameServer


def run(_: "GameServer") -> None:
    while True:
        time.sleep(1)
