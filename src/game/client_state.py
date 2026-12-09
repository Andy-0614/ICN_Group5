import time
from dataclasses import asdict, dataclass, field

from game.rules import is_result


@dataclass
class ClientState:
    server: str = ""
    number: int = 0
    total: int = 0
    winners: int = 0
    first: int = 0
    first_name: str = ""
    name: str = ""
    length: int = 4
    round: int = 0
    on: bool = False
    won: bool = False
    history: list[dict] = field(default_factory=list)
    notice_kind: str = ""
    notice_info: dict = field(default_factory=dict)
    notice_id: int = 0
    connected: bool = False
    entered: bool = False
    ready: bool = False
    entered_count: int = 0
    ready_count: int = 0
    connected_count: int = 0
    closed: bool = False
    # 本局結束的時間 用本機的 monotonic 時鐘 0 代表不限時
    ends_at: float = 0.0
    leaderboard: list[dict] = field(default_factory=list)
    watch_number: int = 0
    watch_history: list[dict] = field(default_factory=list)
    players: list[dict] = field(default_factory=list)

    def apply(self, kind: str, info: dict) -> None:
        if kind == "lobby":
            self.entered_count = int(info["entered"])
            self.ready_count = int(info.get("ready", 0))
            self.connected_count = int(info["connected"])
            self.on = bool(info.get("on", self.on))
            return
        if kind == "player_joined":
            self.total = int(info["total"])
            return
        if kind == "leaderboard":
            self.leaderboard = list(info["rows"])
            return
        if kind == "watch":
            self.watch_number = int(info["number"])
            self.watch_history = list(info["history"])
            self.players = list(info["players"])
            return
        self.notice_kind, self.notice_info = kind, info
        self.notice_id += 1
        if kind == "welcome":
            self.connected = True
            self.on = bool(info.get("on", False))
            self.length = int(info.get("length", self.length))
        elif kind == "entered":
            self.entered = True
        elif kind == "named":
            self.name = str(info["name"])
        elif kind == "resumed":
            self.resume(info)
        elif kind == "resume_failed":
            self.number, self.won, self.entered, self.ready = 0, False, False, False
            self.history = []
        elif kind == "forfeit":
            self.number = 0
        elif kind in ("ready", "unready"):
            self.ready = kind == "ready"
        elif kind == "start":
            self.number = int(info["number"])
            self.total = int(info["total"])
            self.length = int(info["length"])
            self.on, self.won, self.entered, self.ready = True, False, False, False
            self.round += 1
            self.winners, self.first, self.first_name = 0, 0, ""
            self.history = []
            self.watch_number, self.watch_history, self.players = 0, [], []
            self.set_remaining(info)
        elif kind == "joined":
            self.number = int(info["number"])
            self.total = int(info["total"])
            self.length = int(info["length"])
            self.winners = int(info["winners"])
            self.first = int(info["first"])
            self.first_name = str(info.get("first_name", ""))
            self.on, self.won, self.entered, self.ready = True, False, False, False
            self.watch_number, self.watch_history, self.players = 0, [], []
            self.set_remaining(info)
            if not info.get("rejoin"):
                self.round += 1
                self.history = []
        elif kind == "result":
            if is_result(str(info.get("result", ""))):
                self.history.insert(0, {"n": len(self.history) + 1, "guess": info["guess"], "result": info["result"]})
        elif kind == "win":
            self.won = True
        elif kind == "someone_won":
            self.winners = int(info["winners"])
            self.first = int(info["first"])
            self.first_name = str(info.get("first_name", ""))
            self.total = int(info["total"])
        elif kind in ("round_end", "round_stopped", "round_timeout"):
            self.on, self.entered, self.ready, self.number = False, False, False, 0
            self.ends_at = 0.0
            self.entered_count = self.ready_count = 0
            self.winners = int(info["winners"])

    # 重新連線後用 server 給的狀態接回來 不在這一場的話清掉舊紀錄
    def resume(self, info: dict) -> None:
        self.number = int(info["number"])
        self.name = str(info["name"])
        self.on, self.won = bool(info["on"]), bool(info["won"])
        self.entered, self.ready = bool(info["entered"]), bool(info["ready"])
        self.length, self.total = int(info["length"]), int(info["total"])
        self.winners, self.first, self.first_name = int(info["winners"]), int(info["first"]), str(info["first_name"])
        self.connected, self.closed = True, False
        self.set_remaining(info)
        if not self.number:
            self.history = []

    def set_remaining(self, info: dict) -> None:
        seconds = float(info.get("remaining", 0))
        self.ends_at = time.monotonic() + seconds if seconds else 0.0

    # 本局還剩幾秒 不限時回傳 0
    @property
    def remaining(self) -> float:
        if not self.on or not self.ends_at:
            return 0.0
        return max(0.0, self.ends_at - time.monotonic())

    @property
    def playing(self) -> bool:
        return self.on and self.number > 0 and self.connected and not self.closed

    # 自己猜完 退出 沒進這一場 或這一場結束了 就可以看別人
    @property
    def watching(self) -> bool:
        return self.online and bool(self.players) and (self.won or self.number == 0)

    @property
    def online(self) -> bool:
        return self.connected and not self.closed

    def reset(self, server: str) -> None:
        notice_id = self.notice_id
        self.__dict__.update(asdict(ClientState(server=server)))
        self.notice_id = notice_id

    def to_dict(self) -> dict:
        return asdict(self) | {"playing": self.playing, "online": self.online, "remaining": self.remaining,
                                 "watching": self.watching}
