from collections.abc import Callable


class MonitorInput:
    def __init__(self, take_target: Callable[[], str], set_target: Callable[[str], None],
                 on_change: Callable[[], None], stop_round: Callable[[], None]) -> None:
        self.stop_round = stop_round
        self.take_target = take_target
        self.set_target = set_target
        self.on_change = on_change
        self.show_answer = False

    def on_action(self, action: str) -> None:
        if action == "toggle_answer":
            self.show_answer = not self.show_answer
        elif action == "stop_round":
            self.stop_round()
        elif action == "target":
            target = self.take_target()
            if target:
                self.set_target(target)
        self.on_change()
