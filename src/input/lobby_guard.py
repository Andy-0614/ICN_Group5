import time

LOBBY_GUARD_SECONDS = 0.8
LOBBY_COMMANDS = ("s", "r")


class LobbyGuard:
    def __init__(self) -> None:
        self.last_tap = float("-inf")

    def allow(self, command: str) -> bool:
        if command not in LOBBY_COMMANDS:
            return True
        now = time.monotonic()
        if now - self.last_tap < LOBBY_GUARD_SECONDS:
            return False
        self.last_tap = now
        return True
