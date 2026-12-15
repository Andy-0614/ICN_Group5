from collections.abc import Callable

from input.confirm_guard import ConfirmGuard

RANK_TAB, PLAYERS_TAB, BOARD_TAB = "rank", "players", "board"


class MonitorInput:
    def __init__(self, take_target: Callable[[], str], set_target: Callable[[str], None],
                 end_round: Callable[[], bool], kick: Callable[[str], bool],
                 on_change: Callable[[], None], set_time_limit: Callable[[int], bool] = lambda _: False,
                 clear_board: Callable[[], bool] = lambda: False, on_lang: Callable[[], None] = lambda: None,
                 kick_all: Callable[[], bool] = lambda: False,
                 set_mode: Callable[[str], bool] = lambda _: False) -> None:
        self.take_target = take_target
        self.set_target = set_target
        self.end_round = end_round
        self.kick = kick
        self.set_time_limit = set_time_limit
        self.clear_board = clear_board
        self.on_lang = on_lang
        self.kick_all = kick_all
        self.set_mode = set_mode
        self.on_change = on_change
        self.show_answer = False
        self.tab = RANK_TAB
        self.confirm = ConfirmGuard()

    def on_action(self, action: str) -> None:
        name, _, value = action.partition(":")
        if action == "toggle_answer":
            self.show_answer = not self.show_answer
        elif action == "target":
            target = self.take_target()
            if target:
                self.set_target(target)
        elif name == "tab":
            self.tab = value
        elif name == "lang":
            self.on_lang()
        elif name == "limit":
            self.set_time_limit(int(value))
        elif name == "end" and self.confirm.confirm(action):
            self.end_round()
        elif name == "clear" and self.confirm.confirm(action):
            self.clear_board()
        elif name == "kick_all" and self.confirm.confirm(action):
            self.kick_all()
        elif name == "mode" and self.confirm.confirm(action):
            self.set_mode(value)
        elif name == "kick" and self.confirm.confirm(action):
            self.kick(value)
        self.on_change()

    def view(self) -> tuple:
        return self.show_answer, self.tab, self.confirm.armed_keys()
