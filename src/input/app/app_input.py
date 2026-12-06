import time
import tkinter as tk
from collections.abc import Callable

from game.client_state import ClientState
from game.note_marks import MarkTaps, new_marks
from input.lobby_guard import LobbyGuard
from game.rules import duplicate_positions


class AppInput:
    def __init__(self, root: tk.Tk, state: ClientState, on_submit: Callable[[str], None],
                 on_connect: Callable[[], None], on_exit: Callable[[], None], on_change: Callable[[], None]) -> None:
        self.state = state
        self.on_submit = on_submit
        self.on_connect = on_connect
        self.on_exit = on_exit
        self.on_change = on_change
        self.typed = ""
        self.view = "note"
        self.marks = new_marks(state.length)
        self.taps = MarkTaps()
        self.guard = LobbyGuard()
        root.bind("<Key>", self.on_key)
        root.bind("<Tab>", self.toggle_view)

    def on_key(self, event: tk.Event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        if self.is_full() and event.keysym not in ("Return", "BackSpace", "Tab") and event.char:
            self.typed = ""
        if event.char.isdigit():
            self.type_digit(event.char)
        elif event.keysym == "BackSpace":
            self.backspace()
        elif event.keysym == "Return":
            self.submit()

    def toggle_view(self, _: tk.Event) -> str:
        if not self.state.playing:
            return "break"
        self.switch("keypad" if self.view == "note" else "note")
        return "break"

    def on_action(self, action: str) -> None:
        name, _, value = action.partition(":")
        if name == "digit":
            self.type_digit(value)
        elif name == "view":
            self.switch(value)
        elif name == "cmd" and self.guard.allow(value):
            self.command(value)
        elif name == "backspace":
            self.backspace()
        elif name == "submit":
            self.submit()
        elif name == "swipe":
            self.swipe()
        elif name == "mark":
            self.mark(value)
        elif name == "connect":
            self.on_connect()
        elif name == "exit":
            self.on_exit()

    def is_full(self) -> bool:
        return len(self.typed) >= self.state.length

    def type_digit(self, digit: str) -> None:
        if not self.state.playing:
            return
        if self.is_full():
            self.typed = ""
        self.typed += digit
        self.on_change()

    def backspace(self) -> None:
        self.typed = self.typed[:-1]
        self.on_change()

    def submit(self) -> None:
        if not self.state.playing or not self.is_full():
            return
        if not duplicate_positions(self.typed):
            self.on_submit(self.typed)
        self.typed = ""
        self.on_change()

    def command(self, text: str) -> None:
        if self.state.online:
            self.on_submit(text)

    def swipe(self) -> None:
        if self.state.playing:
            self.switch("keypad" if self.view == "note" else "note")

    def switch(self, view: str) -> None:
        self.view = view
        self.on_change()

    def mark(self, value: str) -> None:
        position, _, digit = value.partition(":")
        self.taps.tap(self.marks, int(position), int(digit), time.monotonic())
        self.on_change()

    def clear(self) -> None:
        self.typed = ""
        self.marks = new_marks(self.state.length)
