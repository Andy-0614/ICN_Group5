import time
from typing import TYPE_CHECKING

from input.confirm_guard import CONFIRM_SECONDS, ConfirmGuard
from output import terminal_log

if TYPE_CHECKING:
    from server_side.game_server import GameServer

END_COMMAND = "end"
HELP = f"commands: {END_COMMAND} (twice) force-end the round | help"


# server 終端機指令 沒有可讀的終端機時就只是等待
def run(server: "GameServer") -> None:
    terminal_log.info("server", HELP)
    guard = ConfirmGuard()
    try:
        while True:
            handle(server, guard, input().strip().lower())
    except EOFError:
        while True:
            time.sleep(1)


def handle(server: "GameServer", guard: ConfirmGuard, command: str) -> None:
    if not command:
        return
    if command != END_COMMAND:
        terminal_log.info("server", HELP)
    elif not server.game.on:
        terminal_log.info("server", "no round is running")
    elif not guard.confirm(END_COMMAND):
        terminal_log.info("server", f"type {END_COMMAND} again within {CONFIRM_SECONDS} s to force-end the round")
    else:
        server.force_end()
