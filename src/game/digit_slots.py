from game.rules import duplicate_positions

EMPTY = ""


class DigitSlots:
    def __init__(self, length: int) -> None:
        self.slots = [EMPTY] * length

    @property
    def text(self) -> str:
        return "".join(self.slots)

    def is_full(self) -> bool:
        return EMPTY not in self.slots

    def has_duplicates(self) -> bool:
        return bool(duplicate_positions(self.slots))

    # 填滿或有重複時 再按數字就清空重來
    def type(self, digit: str) -> None:
        if self.is_full() or self.has_duplicates():
            self.clear()
        self.slots[self.slots.index(EMPTY)] = digit

    def clear_at(self, index: int) -> None:
        if 0 <= index < len(self.slots):
            self.slots[index] = EMPTY

    def backspace(self) -> None:
        filled = [index for index, digit in enumerate(self.slots) if digit]
        if filled:
            self.slots[filled[-1]] = EMPTY

    def clear(self) -> None:
        self.slots = [EMPTY] * len(self.slots)

    # 填滿且沒有重複才交出去 不管有沒有交出去都清空
    def take(self) -> str | None:
        ready = self.is_full() and not self.has_duplicates()
        text = self.text
        self.clear()
        return text if ready else None
