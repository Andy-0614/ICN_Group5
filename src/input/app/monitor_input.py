from collections.abc import Callable


class MonitorInput:
    def __init__(self, take_target: Callable[[], str], set_target: Callable[[str], None],
                 on_change: Callable[[], None], stop_round: Callable[[], None],
                 toggle_lang: Callable[[], None], kick_all: Callable[[], None]) -> None:
        self.kick_all = kick_all
        self.stop_round = stop_round
        self.toggle_lang = toggle_lang
        self.take_target = take_target
        self.set_target = set_target
        self.on_change = on_change
        self.show_answer = False

    def on_action(self, action: str) -> None:
        if action == "toggle_answer":
            self.show_answer = not self.show_answer
        elif action == "lang":
            self.toggle_lang()
        elif action == "kick_all":
            self.kick_all()
        elif action == "stop_round":
            self.stop_round()
        elif action == "target":
            target = self.take_target()
            if target:
                self.set_target(target)
        self.on_change()
