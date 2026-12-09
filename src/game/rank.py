from dataclasses import dataclass, field


@dataclass
class PlayerRecord:
    number: int
    name: str = ""
    guesses: int = 0
    order: int = 0
    left: bool = False
    unfinished: bool = False
    history: list[dict] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.order:
            return "won"
        if self.left:
            return "left"
        return "unfinished" if self.unfinished else "playing"


class Rank:
    def __init__(self) -> None:
        self.records: dict[str, PlayerRecord] = {}

    def reset(self, user: dict[str, int], names: dict[str, str] | None = None) -> None:
        names = names or {}
        self.records = {digest: PlayerRecord(number=number, name=names.get(digest, ""))
                        for digest, number in user.items()}

    def has(self, digest: str) -> bool:
        return digest in self.records

    def has_won(self, digest: str) -> bool:
        return digest in self.records and self.records[digest].order > 0

    def add(self, digest: str, number: int, name: str = "") -> None:
        self.records[digest] = PlayerRecord(number=number, name=name)

    def rejoin(self, digest: str) -> int:
        record = self.records[digest]
        record.left = False
        return record.number

    def add_guess(self, digest: str, guess: str = "", result: str = "") -> None:
        record = self.records[digest]
        record.guesses += 1
        record.history.insert(0, {"n": record.guesses, "guess": guess, "result": result})

    # 給觀看的人看 某個編號玩家的猜測紀錄 最新的在最上面
    def history_of(self, number: int) -> list[dict]:
        for record in self.records.values():
            if record.number == number:
                return record.history
        return []

    def players(self) -> list[dict]:
        records = sorted(self.records.values(), key=lambda r: r.number)
        return [{"number": r.number, "name": r.name, "status": r.status, "guesses": r.guesses} for r in records]

    def mark_won(self, digest: str, order: int) -> None:
        self.records[digest].order = order

    def mark_unfinished(self, digest: str) -> None:
        self.records[digest].unfinished = True

    def mark_left(self, digest: str) -> None:
        if digest in self.records:
            self.records[digest].left = True

    def all(self) -> list[PlayerRecord]:
        return list(self.records.values())

    def rows(self) -> list[dict]:
        records = sorted(self.records.values(), key=lambda r: (r.order == 0, r.order, r.number))
        return [{"number": r.number, "name": r.name, "guesses": r.guesses, "order": r.order, "status": r.status}
                for r in records]
