import time

LOBBY_GUARD_SECONDS = 0.8
# 大廳按鈕依序是 進入遊戲(j) 準備好？(s) 連點時第二下不算 和網頁的 lobbyTap 一樣
LOBBY_COMMANDS = ("j", "s")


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
