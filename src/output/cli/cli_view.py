from game.client_state import ClientState
from interface.messages import EN, render_kind
from interface.ui_text import ui
from output import terminal_log
from output.labels import first_label, lobby_label, player_title, timer_label


class CliView:
    def __init__(self, lang: str = EN) -> None:
        self.lang = lang
        self.seen_notice = 0
        self.seen_rows = 0
        self.seen_lobby = (0, 0, 0)
        self.seen_board: list[dict] = []

    def show(self, state: ClientState) -> None:
        self.show_notice(state)
        self.show_lobby(state)
        self.show_board(state)

    # 累積排行有變化才印 沒取名的人不會出現在排行
    def show_board(self, state: ClientState) -> None:
        if state.leaderboard == self.seen_board:
            return
        self.seen_board = list(state.leaderboard)
        if not state.leaderboard:
            return
        terminal_log.show("  " + ui("cli_board_title", self.lang))
        for row in state.leaderboard:
            parts = [f"{row['place']:>2}. {row['name']}", ui("board_solved", self.lang, count=row["solved"])]
            if row["solved"]:
                parts += [ui("board_average", self.lang, value=row["average"]),
                          ui("board_best", self.lang, value=row["best"])]
            terminal_log.show("  " + "  ".join(parts))

    def show_notice(self, state: ClientState) -> None:
        if state.notice_id == self.seen_notice:
            return
        self.seen_notice = state.notice_id
        if len(state.history) > self.seen_rows:
            self.show_history_row(state.history[0])
        else:
            text = render_kind(state.notice_kind, state.notice_info, self.lang)
            terminal_log.show("  " + text.replace("\n", "\n  "))
        self.seen_rows = len(state.history)
        if state.notice_kind in ("start", "joined", "someone_won", "resumed") and state.number:
            self.show_status(state)

    def show_lobby(self, state: ClientState) -> None:
        lobby = (state.entered_count, state.ready_count, state.connected_count)
        if lobby == self.seen_lobby or state.on:
            return
        self.seen_lobby = lobby
        terminal_log.show("  " + lobby_label(state, self.lang))

    def show_history_row(self, item: dict) -> None:
        terminal_log.show(f"  #{item['n']:<3} {item['guess']}  {item['result']}")

    def show_status(self, state: ClientState) -> None:
        parts = [f"[{player_title(state, self.lang)}]", first_label(state, self.lang),
                 ui("winners", self.lang, winners=state.winners, total=state.total), timer_label(state, self.lang)]
        terminal_log.show("  " + "  ".join(part for part in parts if part))
