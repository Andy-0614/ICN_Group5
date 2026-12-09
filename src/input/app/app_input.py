import time
import tkinter as tk
from collections.abc import Callable

from game.client_state import ClientState
from game.digit_slots import DigitSlots
from game.note_marks import MarkTaps, new_marks
from input.confirm_guard import CONFIRM_SECONDS, LEAVE_COMMANDS, ConfirmGuard
from input.lobby_guard import LobbyGuard

DEFAULT_VIEW = "keypad"

MS_PER_SECOND, REDRAW_SLACK_MS = 1000, 50


class AppInput:
    def __init__(self, root: tk.Tk, state: ClientState, on_submit: Callable[[str], None],
                 on_connect: Callable[[], None], on_exit: Callable[[], None], on_change: Callable[[], None],
                 on_rename: Callable[[], None] = lambda: None, on_lang: Callable[[], None] = lambda: None) -> None:
        self.root = root
        self.state = state
        self.on_submit = on_submit
        self.on_connect = on_connect
        self.on_exit = on_exit
        self.on_rename = on_rename
        self.on_lang = on_lang
        self.on_change = on_change
        self.digits = DigitSlots(state.length)
        self.view = DEFAULT_VIEW
        self.menu = ""
        self.rules = False
        self.marks = new_marks(state.length)
        self.taps = MarkTaps()
        self.guard = LobbyGuard()
        self.confirm = ConfirmGuard()
        root.bind("<Key>", self.on_key)
        root.bind("<Tab>", self.toggle_view)

    def on_key(self, event: tk.Event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        if self.rules:
            if event.keysym in ("Escape", "Return"):
                self.set_rules(False)
            return
        if event.keysym == "Escape" and self.menu_open:
            self.close_menu()
            return
        if self.menu_open or not self.state.playing:
            return
        if self.digits.is_full() and event.keysym not in ("Return", "BackSpace", "Tab") and event.char \
                and not event.char.isdigit():
            self.digits.clear()
            self.on_change()
        if event.char.isdigit():
            self.type_digit(event.char)
        elif event.keysym == "BackSpace":
            self.backspace()
        elif event.keysym == "Return":
            self.submit()

    def toggle_view(self, _: tk.Event) -> str:
        if not self.state.playing or self.menu_open or self.rules:
            return "break"
        self.switch("keypad" if self.view == "note" else "note")
        return "break"

    def on_action(self, action: str) -> None:
        name, _, value = action.partition(":")
        if name == "rules":
            self.set_rules(value == "open")
            return
        if self.rules:
            return
        if self.menu_open and name not in ("menu", "cmd"):
            return
        if name == "menu":
            self.open_menu() if value == "open" else self.close_menu()
        elif name == "digit":
            self.type_digit(value)
        elif name == "view":
            self.switch(value)
        elif name == "cmd" and value in LEAVE_COMMANDS:
            self.leave(value)
        elif name == "cmd" and self.guard.allow(value):
            self.menu = ""
            self.command(value)
        elif name == "watch":
            self.command("w" + value)
        elif name == "slot":
            self.clear_slot(int(value))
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
        elif name == "name":
            self.on_rename()
        elif name == "lang":
            self.on_lang()
            self.on_change()

    @property
    def typed(self) -> list[str]:
        return self.slots().slots

    # 位數變了就換一組新的格子
    def slots(self) -> DigitSlots:
        if len(self.digits.slots) != self.state.length:
            self.digits = DigitSlots(self.state.length)
        return self.digits

    def type_digit(self, digit: str) -> None:
        if not self.state.playing:
            return
        self.slots().type(digit)
        self.on_change()

    def clear_slot(self, index: int) -> None:
        self.slots().clear_at(index)
        self.on_change()

    def backspace(self) -> None:
        self.slots().backspace()
        self.on_change()

    def submit(self) -> None:
        if not self.state.playing or not self.slots().is_full():
            return
        text = self.slots().take()
        if text:
            self.on_submit(text)
        self.on_change()

    # 選單只在打開它的畫面有效 畫面換了就當作關掉
    def screen(self) -> str:
        return "play" if self.state.playing else "lobby" if self.state.online else ""

    @property
    def menu_open(self) -> bool:
        return bool(self.menu) and self.menu == self.screen()

    def set_rules(self, open_: bool) -> None:
        self.rules = open_
        self.on_change()

    def open_menu(self) -> None:
        self.menu = self.screen()
        self.on_change()

    def close_menu(self) -> None:
        self.menu = ""
        self.on_change()

    # 離開要按兩次 第一次只會把按鈕變成確認狀態 時間到自動還原
    def leave(self, command: str) -> None:
        if self.confirm.confirm(command):
            self.command(command)
        else:
            self.root.after(CONFIRM_SECONDS * MS_PER_SECOND + REDRAW_SLACK_MS, self.on_change)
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
        self.digits = DigitSlots(self.state.length)
        self.marks = new_marks(self.state.length)
        self.view = DEFAULT_VIEW
        self.menu = ""
