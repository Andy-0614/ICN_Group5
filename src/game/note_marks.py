MARK_NONE, MARK_MAYBE, MARK_NOT = 0, 1, 2
DIGITS = "0123456789"
DOUBLE_TAP_SECONDS = 0.35
MARKS_HINT = "點一下 是可能的數字\n點兩下 是不可能的數字\n已經有標記 再點一下就清除"


def new_marks(length: int) -> list[list[int]]:
    return [[MARK_NONE] * len(DIGITS) for _ in range(length)]


class MarkTaps:
    def __init__(self) -> None:
        self.last_cell: tuple[int, int] | None = None
        self.last_time = 0.0
        self.last_mark = MARK_NONE

    def tap(self, marks: list[list[int]], position: int, digit: int, now: float) -> None:
        cell = (position, digit)
        quick = cell == self.last_cell and now - self.last_time < DOUBLE_TAP_SECONDS
        current = marks[position][digit]
        if quick and self.last_mark == MARK_MAYBE:
            marks[position][digit] = MARK_NOT
        elif quick:
            return
        else:
            marks[position][digit] = MARK_NONE if current else MARK_MAYBE
        self.last_cell, self.last_time, self.last_mark = cell, now, marks[position][digit]
