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
        elif kind == "joined":
            self.number = int(info["number"])
            self.total = int(info["total"])
            self.length = int(info["length"])
            self.winners = int(info["winners"])
            self.first = int(info["first"])
            self.first_name = str(info.get("first_name", ""))
            self.on, self.won, self.entered, self.ready = True, False, False, False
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
        elif kind in ("round_end", "round_stopped"):
            self.on, self.entered, self.ready, self.number = False, False, False, 0
            self.entered_count = self.ready_count = 0
            self.winners = int(info["winners"])

    @property
    def playing(self) -> bool:
        return self.on and self.number > 0 and self.connected and not self.closed

    @property
    def online(self) -> bool:
        return self.connected and not self.closed

    def reset(self, server: str) -> None:
        notice_id = self.notice_id
        self.__dict__.update(asdict(ClientState(server=server)))
        self.notice_id = notice_id

    def to_dict(self) -> dict:
        return asdict(self) | {"playing": self.playing, "online": self.online}
