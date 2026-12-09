import time
from collections.abc import Callable

CONFIRM_SECONDS = 3
LEAVE_COMMANDS = ("x", "q")


# 二段確認 第一次只是武裝 在時限內再按一次同一個動作才算數
class ConfirmGuard:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.armed: dict[str, float] = {}

    def confirm(self, key: str) -> bool:
        now = self.clock()
        if self.armed.get(key, float("-inf")) > now:
            del self.armed[key]
            return True
        self.armed = {key: now + CONFIRM_SECONDS}
        return False

    def is_armed(self, key: str) -> bool:
        return self.armed.get(key, float("-inf")) > self.clock()

    def armed_keys(self) -> frozenset[str]:
        now = self.clock()
        return frozenset(key for key, until in self.armed.items() if until > now)
