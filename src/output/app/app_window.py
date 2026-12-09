import tkinter as tk
from collections.abc import Callable

from game.client_state import ClientState
from game.time_limit import WARNING_SECONDS
from game.rules import duplicate_positions
from interface import theme
from output.app.marks_grid import draw_marks
from output.app.painter import Painter, prepare_windows, set_window_icon
from output.icon_metrics import icon_size_for_text
from output.app.svg_icons import render as render_icon
from game.names import NAME_MAX
from interface.messages import ZH
from interface.ui_text import ui
from output.labels import header_labels

WIDTH, HEIGHT, PAD = 440, 680, 16
BOX_GAP, BOX_MAX = 10, 94
HISTORY_ROW = 34
KEY_W, KEY_H, KEY_STEP_X, KEY_STEP_Y, KEY_TOP = 96, 76, 116, 92, 254
HISTORY_COLUMNS = (WIDTH / 2 - 80, WIDTH / 2 + 80)
LOBBY_BUTTON = (240, 64)
HEADER_Y, PLAYER_SIZE = 28, 18
CLOSE_SIZE = icon_size_for_text("x", PLAYER_SIZE)
CONFIRM_GAP = 8
HELP_SIZE, HELP_GAP = 24, 14
RULES_W, RULES_H, RULES_BUTTON_H = 340, 280, 56
CHIP_W, CHIP_H, CHIP_GAP, CHIPS_PER_ROW = 56, 34, 8, 6
WATCH_ROW = 30
WATCH_COLUMNS = (WIDTH / 2 - 110, WIDTH / 2, WIDTH / 2 + 110)
WATCH_TOP_LOBBY, SWITCH_Y, BOTTOM_PAD = 490, HEIGHT - 32, 16
LOBBY_TOP = 340
NAME_ROW = (70, 280, 220, 72, 40)
BOARD_TOP, BOARD_ROW = 512, 26
LANG_BUTTON = (56, 28)
BOARD_COLUMNS = (PAD + 40, PAD + 64, WIDTH - PAD - 150, WIDTH - PAD - 72, WIDTH - PAD)


class AppWindow:
    def __init__(self, on_action: Callable[[str], None], default_target: str, lang: str = ZH) -> None:
        prepare_windows()
        self.on_action = on_action
        self.lang = lang
        self._after = ""

        self.root = tk.Tk()
        self.root.title("1A2B")
        set_window_icon(self.root)
        self.root.configure(bg=theme.BG)
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIDTH, height=HEIGHT, bg=theme.BG, highlightthickness=0)
        self.canvas.pack()
        self.paint = Painter(self.canvas, on_action)
        self.paint.on_swipe(lambda: on_action("swipe"))
        self.target_entry = tk.Entry(self.root, font=(theme.FONT_FAMILY, 14), bg=theme.PANEL, fg=theme.TEXT,
                                     insertbackground=theme.TEXT, relief="flat", justify="center")
        self.target_entry.insert(0, default_target)
        self.target_entry.bind("<Return>", lambda _: self.on_action("connect"))
        self.name_entry = tk.Entry(self.root, font=(theme.FONT_FAMILY, 14), bg=theme.PANEL, fg=theme.TEXT,
                                   insertbackground=theme.TEXT, relief="flat", justify="center")
        self.name_entry.bind("<Return>", lambda _: self.on_action("name"))

    def target_text(self) -> str:
        return self.target_entry.get()

    def name_text(self) -> str:
        self.root.focus_set()
        return self.name_entry.get()

    def every(self, ms: int, task: Callable[[], None]) -> None:
        def tick() -> None:
            task()
            self._after = self.root.after(ms, tick)
        self._after = self.root.after(ms, tick)

    def on_close(self, callback: Callable[[], None]) -> None:
        self.root.protocol("WM_DELETE_WINDOW", callback)

    def run(self) -> None:
        self.root.mainloop()

    def destroy(self) -> None:
        if self._after:
            self.root.after_cancel(self._after)
        self.root.destroy()

    def render(self, state: ClientState, typed: list[str], view: str, marks: list[list[int]],
               armed: frozenset[str] = frozenset(), rules_open: bool = False) -> None:
        self.canvas.delete("all")
        labels = header_labels(state, self.lang)
        if not state.online:
            self._draw_connect(labels)
        elif not state.playing:
            self._draw_lobby(state, labels)
        elif view == "keypad":
            self._draw_keypad_view(state, labels, typed)
        else:
            self._draw_note_view(state, labels, typed, marks)
        command = "x" if state.playing else "q" if state.online else ""
        action = f"cmd:{command}" if command else "exit"
        color = theme.ERROR if command in armed else theme.TEXT
        help_x = WIDTH - PAD - CLOSE_SIZE - HELP_GAP - HELP_SIZE / 2
        if command in armed:
            self.paint.text(help_x - HELP_SIZE / 2 - CONFIRM_GAP, HEADER_Y, ui("confirm_leave", self.lang), 14, theme.ERROR,
                            anchor="e", bold=True)
        self.paint.icon_button(WIDTH - PAD - CLOSE_SIZE / 2, HEADER_Y, "x", CLOSE_SIZE, color, action)
        self.paint.icon_button(help_x, HEADER_Y, "circle-help", HELP_SIZE, theme.TEXT, "rules:open")
        if not state.playing:
            self._lang_button()
        if rules_open:
            self._draw_rules(state)

    # 說明 A 跟 B 的意思 點旁邊的暗處或按鈕關閉
    def _draw_rules(self, state: ClientState) -> None:
        shade = self.paint.new_tag()
        self.paint.rect(0, 0, WIDTH, HEIGHT, theme.SHADE, shade, radius=0)
        self.paint.bind(shade, "rules:close")
        left, top = (WIDTH - RULES_W) / 2, (HEIGHT - RULES_H) / 2
        self.paint.rect(left, top, RULES_W, RULES_H, theme.BG, self.paint.new_tag())
        self.paint.text(WIDTH / 2, top + 40, ui("rules_title", self.lang), 18, theme.TEXT, bold=True)
        body = ui("rules_body", self.lang, length=state.length)
        self.paint.text(WIDTH / 2, top + 70, body, 15, theme.TEXT, anchor="n", max_width=RULES_W - 2 * PAD)
        button_top = top + RULES_H - RULES_BUTTON_H - 20
        button_width = RULES_W - 2 * PAD - 8
        tag = self.paint.new_tag()
        self.paint.rect((WIDTH - button_width) / 2, button_top, button_width, RULES_BUTTON_H, theme.ACCENT, tag)
        self.paint.text(WIDTH / 2, button_top + RULES_BUTTON_H / 2, ui("rules_close", self.lang), 18, theme.BOX_TEXT,
                        bold=True, tag=tag)
        self.paint.bind(tag, "rules:close")

    # 連線畫面與大廳左上角切換語言 顯示的是另一種語言的名稱
    def _lang_button(self) -> None:
        width, height = LANG_BUTTON
        tag = self.paint.new_tag()
        self.paint.rect(PAD, HEADER_Y - height / 2, width, height, theme.PANEL, tag, radius=8)
        self.paint.text(PAD + width / 2, HEADER_Y, ui("lang_toggle", self.lang), 13, theme.TEXT, bold=True, tag=tag)
        self.paint.bind(tag, "lang")

    def _draw_connect(self, labels: dict[str, str]) -> None:
        self.paint.text(WIDTH / 2, 150, "1A2B", 64, theme.TEXT, bold=True)
        self.paint.text(WIDTH / 2, 222, ui("connect_target", self.lang), 14, theme.MUTED)
        self.paint.rect(PAD + 44, 242, WIDTH - 2 * PAD - 88, 48, theme.PANEL, self.paint.new_tag())
        self.canvas.create_window(WIDTH / 2, 266, window=self.target_entry, width=WIDTH - 2 * PAD - 112, height=30)
        self.target_entry.focus_set()
        tag = self.paint.new_tag()
        self.paint.rect((WIDTH - 240) / 2, 310, 240, 64, theme.BOX, tag)
        self.paint.text(WIDTH / 2, 342, ui("connect", self.lang), 22, theme.BOX_TEXT, bold=True, tag=tag)
        self.paint.bind(tag, "connect")
        self.paint.text(WIDTH / 2, 410, labels["notice"], 14, theme.MUTED, max_width=WIDTH - 2 * PAD)

    def _draw_lobby(self, state: ClientState, labels: dict[str, str]) -> None:
        self.paint.text(WIDTH / 2, 150, "1A2B", 64, theme.TEXT, bold=True)
        self.paint.text(WIDTH / 2, 206, labels["server"], 14, theme.MUTED)
        self.paint.text(WIDTH / 2, 240, labels["lobby"], 16, theme.TEXT)
        self._draw_name_row(state.name)
        if state.on:
            self._lobby_button(LOBBY_TOP, theme.BOX, theme.BOX_TEXT, "log-in", ui("join_round", self.lang), "cmd:j")
        elif state.ready:
            self._lobby_button(LOBBY_TOP, theme.PANEL, theme.MAYBE, "", ui("ready_done", self.lang), "cmd:s")
        elif state.entered:
            self._lobby_button(LOBBY_TOP, theme.ACCENT, theme.BOX_TEXT, "play", ui("ready_q", self.lang), "cmd:s")
        else:
            self._lobby_button(LOBBY_TOP, theme.BOX, theme.BOX_TEXT, "log-in", ui("enter", self.lang), "cmd:j")
        self.paint.text(WIDTH / 2, LOBBY_TOP + LOBBY_BUTTON[1] + 20, labels["notice"], 14, theme.MUTED,
                        anchor="n", max_width=WIDTH - 2 * PAD)
        if not state.watching:
            self._draw_board(state, BOARD_TOP)
            return
        chips_bottom = self._draw_watch(state, WATCH_TOP_LOBBY)
        if not state.watch_number:
            self._draw_board(state, chips_bottom + 16)

    # 猜完 退出 沒進這一場或這一場結束的人 點玩家編號 看那個人猜了什麼 回傳排完玩家編號按鈕的下緣
    def _draw_watch(self, state: ClientState, top: float) -> float:
        hint = ui("watch_title", self.lang, number=state.watch_number) if state.watch_number \
            else ui("watch_hint", self.lang)
        self.paint.text(WIDTH / 2, top, hint, 12, theme.MUTED)
        chips_bottom = self._draw_watch_chips(state, top + 18)
        if state.watch_number:
            self._draw_watch_history(state, chips_bottom + 16)
        return chips_bottom

    def _draw_watch_chips(self, state: ClientState, top: float) -> float:
        count = len(state.players)
        for index, player in enumerate(state.players):
            row, column = index // CHIPS_PER_ROW, index % CHIPS_PER_ROW
            in_row = min(CHIPS_PER_ROW, count - row * CHIPS_PER_ROW)
            left = (WIDTH - in_row * CHIP_W - (in_row - 1) * CHIP_GAP) / 2
            x, y = left + column * (CHIP_W + CHIP_GAP), top + row * (CHIP_H + CHIP_GAP)
            is_selected = player["number"] == state.watch_number
            ink = theme.TEXT
            if player["status"] == "won":
                ink = theme.ACCENT
            elif player["status"] in ("left", "unfinished"):
                ink = theme.MUTED
            tag = self.paint.new_tag()
            self.paint.rect(x, y, CHIP_W, CHIP_H, theme.BOX if is_selected else theme.PANEL, tag, radius=10)
            label = player.get("name") or ui("number_short", self.lang, number=player["number"])
            self.paint.text(x + CHIP_W / 2, y + CHIP_H / 2, label, 15, ink, bold=True, tag=tag, max_width=CHIP_W - 8)
            # 再點一次同一個編號就隱藏
            self.paint.bind(tag, f"watch:{0 if is_selected else player['number']}")
        rows = (count + CHIPS_PER_ROW - 1) // CHIPS_PER_ROW
        return top + rows * (CHIP_H + CHIP_GAP)

    def _draw_watch_history(self, state: ClientState, top: float) -> None:
        max_rows = int((HEIGHT - BOTTOM_PAD - top) // WATCH_ROW)
        win_result = f"{state.length}A0B"
        for row, item in enumerate(state.watch_history[:max_rows]):
            y = top + row * WATCH_ROW
            color = theme.ACCENT if item["result"] == win_result else theme.TEXT
            self.paint.text(WATCH_COLUMNS[0], y, str(item["n"]), 13, theme.MUTED)
            self.paint.text(WATCH_COLUMNS[1], y, item["guess"], 18, color, bold=True)
            self.paint.text(WATCH_COLUMNS[2], y, item["result"], 18, color, bold=True)

    # 大廳的累積排行 自己的名字用玩家色標出來
    def _draw_board(self, state: ClientState, top: float) -> None:
        if not state.leaderboard:
            return
        self.paint.text(WIDTH / 2, top, ui("leaderboard", self.lang), 13, theme.MUTED)
        place_x, name_x, solved_x, average_x, best_x = BOARD_COLUMNS
        max_rows = int((HEIGHT - BOTTOM_PAD - top) // BOARD_ROW) - 1
        for index, row in enumerate(state.leaderboard[:max_rows]):
            y = top + (index + 1) * BOARD_ROW
            me = bool(state.name) and row["name"].casefold() == state.name.casefold()
            ink = theme.PLAYER if me else theme.TEXT
            self.paint.text(place_x, y, f"{row['place']}.", 14, ink, anchor="e", bold=me)
            self.paint.text(name_x, y, row["name"], 14, ink, anchor="w", bold=me, max_width=solved_x - name_x - 70)
            self.paint.text(solved_x, y, ui("board_solved", self.lang, count=row["solved"]), 13, theme.MUTED, anchor="e")
            if row["solved"]:
                self.paint.text(average_x, y, ui("board_average", self.lang, value=row["average"]), 13, theme.MUTED, anchor="e")
                self.paint.text(best_x, y, ui("board_best", self.lang, value=row["best"]), 13, theme.MUTED, anchor="e")

    # 大廳的名字欄 正在輸入時不覆蓋 其他時候顯示目前的名字
    def _draw_name_row(self, name: str) -> None:
        left, top, entry_w, button_w, height = NAME_ROW
        hint = ui("name_label" if name else "name_label_unnamed", self.lang, max=NAME_MAX)
        self.paint.text(WIDTH / 2, top - 12, hint, 12, theme.MUTED)
        self.paint.rect(left, top, entry_w, height, theme.PANEL)
        self.canvas.create_window(left + entry_w / 2, top + height / 2, window=self.name_entry,
                                  width=entry_w - 20, height=height - 12)
        if self.root.focus_get() is not self.name_entry and self.name_entry.get() != name:
            self.name_entry.delete(0, "end")
            self.name_entry.insert(0, name)
        tag = self.paint.new_tag()
        button_left = left + entry_w + 8
        self.paint.rect(button_left, top, button_w, height, theme.BOX, tag)
        self.paint.text(button_left + button_w / 2, top + height / 2, ui("save", self.lang), 15, theme.BOX_TEXT, bold=True, tag=tag)
        self.paint.bind(tag, "name")

    def _lobby_button(self, top: int, fill: str, ink: str, icon: str, text: str, action: str) -> None:
        tag = self.paint.new_tag()
        self.paint.rect((WIDTH - LOBBY_BUTTON[0]) / 2, top, *LOBBY_BUTTON, fill, tag)
        center_y = top + LOBBY_BUTTON[1] / 2
        if icon:
            self.paint.icon_text(WIDTH / 2, center_y, icon, text, 22, ink, tag=tag)
        else:
            self.paint.text(WIDTH / 2, center_y, text, 20, ink, bold=True, tag=tag)
        if action:
            self.paint.bind(tag, action)

    def _draw_header(self, labels: dict[str, str], urgent: bool = False) -> None:
        self.paint.text(PAD, HEADER_Y, labels["number"], PLAYER_SIZE, theme.PLAYER, anchor="w", bold=True)
        self.paint.text(PAD, 60, labels["first"], 15, theme.TEXT, anchor="w")
        self.paint.text(WIDTH / 2, 60, labels["timer"], 15, theme.ERROR if urgent else theme.TEXT, bold=True)
        self.paint.text(WIDTH - PAD, 60, labels["winners"], 15, theme.TEXT, anchor="e")

    def _draw_note_view(self, state: ClientState, labels: dict[str, str], typed: list[str],
                        marks: list[list[int]]) -> None:
        self._draw_header(labels, 0 < state.remaining <= WARNING_SECONDS)
        self._digit_boxes(84, state.length, typed, height=84)
        bottom = draw_marks(self.paint, PAD, 210, WIDTH - 2 * PAD, 160, marks, self.lang)
        self.paint.text(WIDTH / 2, bottom + 8, ui("marks_hint", self.lang), 12, theme.MUTED, anchor="n")
        self._history(bottom + 84, state)
        self.paint.icon_button(WIDTH / 2, HEIGHT - 32, "keyboard", 28, theme.TEXT, "view:keypad")

    def _draw_keypad_view(self, state: ClientState, labels: dict[str, str], typed: list[str]) -> None:
        self._draw_header(labels, 0 < state.remaining <= WARNING_SECONDS)
        self._digit_boxes(84, state.length, typed, height=84)
        self.paint.text(WIDTH / 2, 211, labels["notice"], 20, theme.WARN, bold=True, max_width=WIDTH - 2 * PAD)
        if state.watching:
            self._draw_watch(state, KEY_TOP)
            self.paint.icon_button(WIDTH / 2, SWITCH_Y, "notebook-text", 28, theme.TEXT, "view:note")
            return
        for index in range(9):
            digit = str(index + 1)
            self._key(index % 3, index // 3, f"digit:{digit}", text=digit)
        self._key(0, 3, "digit:0", text="0")
        self._key(1, 3, "submit", icon="send", color=theme.ACCENT, span=2)
        self.paint.icon_button(WIDTH / 2, HEIGHT - 32, "notebook-text", 28, theme.TEXT, "view:note")

    # 點哪一格就清掉那一格
    def _digit_boxes(self, top: int, length: int, typed: list[str], height: int) -> None:
        size = int(min(BOX_MAX, (WIDTH - 2 * PAD - BOX_GAP * (length - 1)) / length))
        left = (WIDTH - size * length - BOX_GAP * (length - 1)) / 2
        duplicates = duplicate_positions(typed)
        for index in range(length):
            tag = self.paint.new_tag()
            x = left + index * (size + BOX_GAP)
            self.paint.rect(x, top, size, height, theme.ERROR if index in duplicates else theme.BOX, tag)
            if index < len(typed) and typed[index]:
                self.paint.text(x + size / 2, top + height / 2, typed[index], 44, theme.BOX_TEXT, bold=True, tag=tag)
            self.paint.bind(tag, f"slot:{index}")

    def _history(self, top: float, state: ClientState) -> None:
        for x, title in zip(HISTORY_COLUMNS, ("guess", "1a2b")):
            self.paint.text(x, top, title, 14, theme.MUTED)
        max_rows = int((HEIGHT - 64 - top) // HISTORY_ROW)
        win_result = f"{state.length}A0B"
        for row, item in enumerate(state.history[:max_rows]):
            y = top + HISTORY_ROW * (row + 1)
            color = theme.ACCENT if item["result"] == win_result else theme.TEXT
            for x, value in zip(HISTORY_COLUMNS, (item["guess"], item["result"])):
                self.paint.text(x, y, value, 20, color, bold=True)

    def _key(self, col: int, row: int, action: str, text: str = "", icon: str = "", color: str = theme.KEY,
             span: int = 1) -> None:
        width = KEY_W + (span - 1) * KEY_STEP_X
        center_x = WIDTH / 2 + (col - 1 + (span - 1) / 2) * KEY_STEP_X
        top = KEY_TOP + row * KEY_STEP_Y
        center_y = top + KEY_H / 2
        tag = self.paint.new_tag()
        ink = theme.BOX_TEXT if color == theme.ACCENT else theme.TEXT
        self.paint.rect(center_x - width / 2, top, width, KEY_H, color, tag)
        if icon:
            self.paint.image(center_x, center_y, ("icon", icon, 28, ink), lambda: render_icon(icon, 28, ink), tag=tag)
        else:
            self.paint.text(center_x, center_y, text, 28, ink, bold=True, tag=tag)
        self.paint.bind(tag, action)
