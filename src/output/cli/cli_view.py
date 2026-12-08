from game.client_state import ClientState
from game.time_limit import clock_text
from interface.messages import render_kind
from output import terminal_log


class CliView:
    def __init__(self) -> None:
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
        terminal_log.show("  leaderboard (set a name with n NAME to be ranked):")
        for row in state.leaderboard:
            average = f"  avg {row['average']}  best {row['best']}" if row["solved"] else ""
            terminal_log.show(f"  {row['place']:>2}. {row['name']}  solved {row['solved']}/{row['played']}{average}")

    def show_notice(self, state: ClientState) -> None:
        if state.notice_id == self.seen_notice:
            return
        self.seen_notice = state.notice_id
        if len(state.history) > self.seen_rows:
            self.show_history_row(state.history[0])
        else:
            text = render_kind(state.notice_kind, state.notice_info)
            terminal_log.show("  " + text.replace("\n", "\n  "))
        self.seen_rows = len(state.history)
        if state.notice_kind in ("start", "joined", "someone_won", "resumed") and state.number:
            self.show_status(state)

    def show_lobby(self, state: ClientState) -> None:
        lobby = (state.entered_count, state.ready_count, state.connected_count)
        if lobby == self.seen_lobby or state.on:
            return
        self.seen_lobby = lobby
        terminal_log.show(f"  entered {lobby[0]}/{lobby[2]}  ready {lobby[1]}/{lobby[0]}")

    def show_history_row(self, item: dict) -> None:
        terminal_log.show(f"  #{item['n']:<3} {item['guess']}  {item['result']}")

    def show_status(self, state: ClientState) -> None:
        first = f"player {state.first}" if state.first else "-"
        time_left = f"  time left {clock_text(state.remaining)}" if state.ends_at else ""
        terminal_log.show(f"  [player {state.number}] first winner {first}  winners {state.winners}/{state.total}"
                          + time_left)
