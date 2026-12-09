import tkinter as tk
from collections.abc import Callable

from game.client_state import ClientState
from game.rules import duplicate_positions
from interface import theme
from env.config_file import load_json, update_json
from output.app.marks_grid import draw_marks
from output.app.painter import Painter, prepare_windows, set_window_icon
from output.icon_metrics import icon_size_for_text
from output.app.svg_icons import render as render_icon
from interface.ui_text import next_lang, pick_lang, ui
from output.labels import header_labels

WIDTH, HEIGHT, PAD = 440, 680, 16
BOX_GAP, BOX_MAX = 10, 94
HISTORY_ROW = 34
KEY_W, KEY_H, KEY_STEP_X, KEY_STEP_Y, KEY_TOP = 96, 76, 116, 92, 254
HISTORY_COLUMNS = (WIDTH / 2 - 80, WIDTH / 2 + 80)
LOBBY_BUTTON = (240, 64)
HEADER_Y, PLAYER_SIZE = 28, 18
CLOSE_SIZE = icon_size_for_text("x", PLAYER_SIZE)
HELP_SIZE, HELP_GAP = 24, 14
RULES_W, RULES_H = 340, 280
LOBBY_TOP = 276
SWITCH_Y, SWITCH_HINT_GAP = HEIGHT - 32, 22
CHIP_W, CHIP_H, CHIP_GAP, CHIPS_PER_ROW = 60, 40, 8, 6
WATCH_ROW = 30
WATCH_COLUMNS = (WIDTH / 2 - 110, WIDTH / 2, WIDTH / 2 + 110)
MENU_W, MENU_H, MENU_BUTTON_H, MENU_GAP = 300, 236, 56, 14
LANG_BUTTON = (PAD + 40, HEADER_Y, 80, 32)


class AppWindow:
    def __init__(self, on_action: Callable[[str], None], default_target: str) -> None:
        prepare_windows()
        self.on_action = on_action
        self._after = ""
        self.lang = pick_lang(str(load_json().get("lang", "")))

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

    def toggle_lang(self) -> None:
        self.lang = next_lang(self.lang)
        update_json({"lang": self.lang})

    def t(self, key: str, **info) -> str:
        return ui(key, self.lang, **info)

    def target_text(self) -> str:
        return self.target_entry.get()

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
               menu_open: bool = False, rules_open: bool = False) -> None:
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
        action = "menu:open" if state.online else "exit"
        self.paint.icon_button(WIDTH - PAD - CLOSE_SIZE / 2, HEADER_Y, "x", CLOSE_SIZE, theme.TEXT, action)
        help_x = WIDTH - PAD - CLOSE_SIZE - HELP_GAP - HELP_SIZE / 2
        self.paint.icon_button(help_x, HEADER_Y, "circle-help", HELP_SIZE, theme.TEXT, "rules:open")
        if not state.playing:
            self._lang_button()
        if rules_open:
            self._draw_rules(state)
        elif menu_open:
            self._draw_menu(state)

    # 說明 A 跟 B 的意思
    def _draw_rules(self, state: ClientState) -> None:
        shade = self.paint.new_tag()
        self.paint.rect(0, 0, WIDTH, HEIGHT, theme.SHADE, shade, radius=0)
        self.paint.bind(shade, "rules:close")
        left, top = (WIDTH - RULES_W) / 2, (HEIGHT - RULES_H) / 2
        self.paint.rect(left, top, RULES_W, RULES_H, theme.BG, self.paint.new_tag())
        self.paint.text(WIDTH / 2, top + 40, self.t("rules_title"), 18, theme.TEXT, bold=True)
        body = self.t("rules_body", length=state.length)
        self.paint.text(WIDTH / 2, top + 70, body, 15, theme.TEXT, anchor="n", max_width=RULES_W - 2 * PAD)
        button_top = top + RULES_H - MENU_BUTTON_H - 20
        tag = self.paint.new_tag()
        width = RULES_W - 2 * PAD - 8
        self.paint.rect((WIDTH - width) / 2, button_top, width, MENU_BUTTON_H, theme.ACCENT, tag)
        self.paint.text(WIDTH / 2, button_top + MENU_BUTTON_H / 2, self.t("rules_close"), 18, theme.BOX_TEXT,
                        bold=True, tag=tag)
        self.paint.bind(tag, "rules:close")

    def _lang_button(self) -> None:
        center_x, center_y, width, height = LANG_BUTTON
        tag = self.paint.new_tag()
        self.paint.rect(center_x - width / 2, center_y - height / 2, width, height, theme.PANEL, tag, radius=8)
        self.paint.icon_text(center_x, center_y, "globe", self.t("lang_button"), 13, theme.MUTED, tag=tag)
        self.paint.bind(tag, "lang")

    # 叉叉按下後 置中的確認選單
    def _draw_menu(self, state: ClientState) -> None:
        shade = self.paint.new_tag()
        self.paint.rect(0, 0, WIDTH, HEIGHT, theme.SHADE, shade, radius=0)
        self.paint.bind(shade, "menu:close")
        left, top = (WIDTH - MENU_W) / 2, (HEIGHT - MENU_H) / 2
        self.paint.rect(left, top, MENU_W, MENU_H, theme.BG, self.paint.new_tag())
        title, leave_text, leave_action = (self.t("menu_quit_ask"), self.t("menu_quit"), "cmd:x") if state.playing \
            else (self.t("menu_offline_ask"), self.t("menu_offline"), "cmd:q")
        self.paint.text(WIDTH / 2, top + 40, title, 18, theme.TEXT, bold=True)
        first = top + 76
        self._menu_button(first, leave_text, theme.PANEL, theme.WARN, leave_action)
        self._menu_button(first + MENU_BUTTON_H + MENU_GAP, self.t("menu_stay"), theme.ACCENT, theme.BOX_TEXT, "menu:close")

    def _menu_button(self, top: float, text: str, fill: str, ink: str, action: str) -> None:
        tag = self.paint.new_tag()
        width = MENU_W - 2 * PAD - 8
        self.paint.rect((WIDTH - width) / 2, top, width, MENU_BUTTON_H, fill, tag)
        self.paint.text(WIDTH / 2, top + MENU_BUTTON_H / 2, text, 18, ink, bold=True, tag=tag)
        self.paint.bind(tag, action)

    def _draw_connect(self, labels: dict[str, str]) -> None:
        self.paint.text(WIDTH / 2, 150, "1A2B", 64, theme.TEXT, bold=True)
        self.paint.text(WIDTH / 2, 222, self.t("connect_label"), 14, theme.MUTED)
        self.paint.rect(PAD + 44, 242, WIDTH - 2 * PAD - 88, 48, theme.PANEL, self.paint.new_tag())
        self.canvas.create_window(WIDTH / 2, 266, window=self.target_entry, width=WIDTH - 2 * PAD - 112, height=30)
        self.target_entry.focus_set()
        tag = self.paint.new_tag()
        self.paint.rect((WIDTH - 240) / 2, 310, 240, 64, theme.BOX, tag)
        self.paint.text(WIDTH / 2, 342, self.t("connect"), 22, theme.BOX_TEXT, bold=True, tag=tag)
        self.paint.bind(tag, "connect")
        self.paint.text(WIDTH / 2, 410, labels["notice"], 14, theme.MUTED, max_width=WIDTH - 2 * PAD)

    def _draw_lobby(self, state: ClientState, labels: dict[str, str]) -> None:
        self.paint.text(WIDTH / 2, 150, "1A2B", 64, theme.TEXT, bold=True)
        self.paint.text(WIDTH / 2, 206, labels["server"], 14, theme.MUTED)
        self.paint.text(WIDTH / 2, 240, labels["lobby"], 16, theme.TEXT)
        if state.on and state.quit:
            self._lobby_button(LOBBY_TOP, theme.ACCENT, theme.BOX_TEXT, "log-in", self.t("rejoin"), "cmd:r")
        elif state.on:
            self._lobby_button(LOBBY_TOP, theme.BOX_DISABLED, theme.MUTED, "", self.t("in_progress"), "")
        elif state.ready:
            self._lobby_button(LOBBY_TOP, theme.PANEL, theme.WARN, "", self.t("cancel_ready"), "cmd:s")
        elif state.last_to_ready:
            self._lobby_button(LOBBY_TOP, theme.ACCENT, theme.BOX_TEXT, "play", self.t("start_game"), "cmd:s")
        else:
            self._lobby_button(LOBBY_TOP, theme.BOX, theme.BOX_TEXT, "log-in", self.t("ready"), "cmd:s")
        self.paint.text(WIDTH / 2, LOBBY_TOP + LOBBY_BUTTON[1] + 20, labels["notice"], 14, theme.MUTED,
                        anchor="n", max_width=WIDTH - 2 * PAD)
        if state.watching:
            self._draw_watch(state, LOBBY_TOP + LOBBY_BUTTON[1] + 84)

    # 猜完的人 點玩家編號 看那個人猜了什麼
    def _draw_watch(self, state: ClientState, top: float) -> None:
        hint = self.t("watch_title", number=state.watch_number) if state.watch_number else self.t("watch_hint")
        self.paint.text(WIDTH / 2, top, hint, 12, theme.MUTED)
        rows = (len(state.players) + CHIPS_PER_ROW - 1) // CHIPS_PER_ROW
        for index, player in enumerate(state.players):
            in_row = min(CHIPS_PER_ROW, len(state.players) - index // CHIPS_PER_ROW * CHIPS_PER_ROW)
            row_left = (WIDTH - in_row * CHIP_W - (in_row - 1) * CHIP_GAP) / 2
            x = row_left + index % CHIPS_PER_ROW * (CHIP_W + CHIP_GAP)
            y = top + 18 + index // CHIPS_PER_ROW * (CHIP_H + CHIP_GAP)
            selected = player["number"] == state.watch_number
            ink = theme.ACCENT if player["status"] == "won" else theme.MUTED if player["status"] == "left" else theme.TEXT
            tag = self.paint.new_tag()
            self.paint.rect(x, y, CHIP_W, CHIP_H, theme.BOX if selected else theme.PANEL, tag, radius=10)
            self.paint.text(x + CHIP_W / 2, y + CHIP_H / 2, self.t("player_chip", number=player["number"]), 15, ink, bold=True, tag=tag)
            # 再點一次同一個編號就隱藏
            self.paint.bind(tag, f"watch:{0 if selected else player['number']}")
        history_top = top + 18 + rows * (CHIP_H + CHIP_GAP) + 16
        max_rows = int((SWITCH_Y - 30 - history_top) // WATCH_ROW)
        win_result = f"{state.length}A0B"
        for row, item in enumerate(state.watch_history[:max_rows]):
            y = history_top + row * WATCH_ROW
            color = theme.ACCENT if item["result"] == win_result else theme.TEXT
            self.paint.text(WATCH_COLUMNS[0], y, str(item["n"]), 13, theme.MUTED)
            self.paint.text(WATCH_COLUMNS[1], y, item["guess"], 18, color, bold=True)
            self.paint.text(WATCH_COLUMNS[2], y, item["result"], 18, color, bold=True)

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

    def _draw_header(self, labels: dict[str, str]) -> None:
        self.paint.text(PAD, HEADER_Y, labels["number"], PLAYER_SIZE, theme.PLAYER, anchor="w", bold=True)
        self.paint.text(PAD, 60, labels["first"], 15, theme.TEXT, anchor="w")
        self.paint.text(WIDTH - PAD, 60, labels["winners"], 15, theme.TEXT, anchor="e")

    def _switch_button(self, icon: str, hint: str, action: str) -> None:
        self.paint.icon_button(WIDTH / 2, SWITCH_Y, icon, 28, theme.TEXT, action)
        self.paint.text(WIDTH / 2 + SWITCH_HINT_GAP, SWITCH_Y, hint, 12, theme.MUTED, anchor="w")

    def _draw_note_view(self, state: ClientState, labels: dict[str, str], typed: list[str],
                        marks: list[list[int]]) -> None:
        self._draw_header(labels)
        self._digit_boxes(84, state.length, typed, height=84)
        bottom = draw_marks(self.paint, PAD, 210, WIDTH - 2 * PAD, 160, marks, self.lang)
        self.paint.text(WIDTH / 2, bottom + 8, self.t("marks_hint"), 12, theme.MUTED, anchor="n")
        self._history(bottom + 84, state)
        self._switch_button("keyboard", self.t("to_keypad"), "view:keypad")

    def _draw_keypad_view(self, state: ClientState, labels: dict[str, str], typed: list[str]) -> None:
        self._draw_header(labels)
        self._digit_boxes(84, state.length, typed, height=84)
        self.paint.text(WIDTH / 2, 211, labels["notice"], 20, theme.WARN, bold=True, max_width=WIDTH - 2 * PAD)
        if state.watching:
            self._draw_watch(state, KEY_TOP)
            self._switch_button("notebook-text", self.t("to_note"), "view:note")
            return
        for index in range(9):
            digit = str(index + 1)
            self._key(index % 3, index // 3, f"digit:{digit}", text=digit)
        self._key(0, 3, "digit:0", text="0")
        self._key(1, 3, "submit", icon="send", color=theme.ACCENT, span=2)
        self._switch_button("notebook-text", self.t("to_note"), "view:note")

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
