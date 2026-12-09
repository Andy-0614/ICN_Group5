from dataclasses import asdict, dataclass, field

from game.rules import is_result


@dataclass
class ClientState:
    server: str = ""
    number: int = 0
    total: int = 0
    winners: int = 0
    first: int = 0
    length: int = 4
    round: int = 0
    on: bool = False
    won: bool = False
    history: list[dict] = field(default_factory=list)
    notice_kind: str = ""
    notice_info: dict = field(default_factory=dict)
    notice_id: int = 0
    connected: bool = False
    ready: bool = False
    quit: bool = False
    watch_number: int = 0
    watch_history: list[dict] = field(default_factory=list)
    players: list[dict] = field(default_factory=list)
    ready_count: int = 0
    connected_count: int = 0
    closed: bool = False

    def apply(self, kind: str, info: dict) -> None:
        if kind == "lobby":
            self.ready_count = int(info.get("ready", 0))
            self.connected_count = int(info["connected"])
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
        elif kind == "forfeit":
            self.number, self.quit = 0, True
        elif kind == "rejoin":
            self.number, self.quit, self.won = int(info["number"]), False, False
            self.total = int(info["total"])
            self.length = int(info["length"])
            self.winners = int(info["winners"])
            self.first = int(info["first"])
        elif kind in ("ready", "unready"):
            self.ready = kind == "ready"
        elif kind == "start":
            self.number = int(info["number"])
            self.total = int(info["total"])
            self.length = int(info["length"])
            self.on, self.won, self.ready, self.quit = True, False, False, False
            self.round += 1
            self.winners, self.first = 0, 0
            self.history = []
            self.watch_number, self.watch_history, self.players = 0, [], []
        elif kind == "result":
            if is_result(str(info.get("result", ""))):
                self.history.insert(0, {"n": len(self.history) + 1, "guess": info["guess"], "result": info["result"]})
        elif kind == "win":
            self.won = True
        elif kind == "someone_won":
            self.winners = int(info["winners"])
            self.first = int(info["first"])
            self.total = int(info["total"])
        elif kind in ("round_end", "stopped"):
            self.on, self.ready, self.quit, self.number = False, False, False, 0
            self.ready_count = 0
            self.winners = int(info["winners"])

    @property
    def playing(self) -> bool:
        return self.on and self.number > 0 and self.connected and not self.closed

    # 其他人都準備好了 只差自己
    @property
    def last_to_ready(self) -> bool:
        return not self.ready and self.connected_count > 0 and self.ready_count == self.connected_count - 1

    # 自己猜完 退出 或這一場結束了 就可以看別人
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
        return asdict(self) | {"playing": self.playing, "online": self.online,
                                 "last_to_ready": self.last_to_ready,
                                 "watching": self.watching}
