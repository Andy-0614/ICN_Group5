import time
from typing import TYPE_CHECKING

from output import terminal_log

if TYPE_CHECKING:
    from server_side.game_server import GameServer

STOP_COMMAND = "stop"
IDLE_SECONDS = 1


def run(server: "GameServer") -> None:
    terminal_log.info("server", f"type {STOP_COMMAND} to end the current round")
    try:
        while True:
            if input().strip().lower() == STOP_COMMAND:
                server.stop_round()
    except EOFError:
        # 沒有 stdin 可讀 改成單純等待
        while True:
            time.sleep(IDLE_SECONDS)
