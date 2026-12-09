from dataclasses import dataclass, field


@dataclass
class PlayerRecord:
    number: int
    guesses: int = 0
    order: int = 0
    left: bool = False
    history: list[dict] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.order:
            return "won"
        return "left" if self.left else "playing"


class Rank:
    def __init__(self) -> None:
        self.records: dict[str, PlayerRecord] = {}

    def reset(self, user: dict[str, int]) -> None:
        self.records = {digest: PlayerRecord(number=number) for digest, number in user.items()}

    def add_guess(self, digest: str, guess: str = "", result: str = "") -> None:
        record = self.records[digest]
        record.guesses += 1
        record.history.insert(0, {"n": record.guesses, "guess": guess, "result": result})

    def history_of(self, number: int) -> list[dict]:
        for record in self.records.values():
            if record.number == number:
                return record.history
        return []

    def players(self) -> list[dict]:
        records = sorted(self.records.values(), key=lambda r: r.number)
        return [{"number": r.number, "status": r.status, "guesses": r.guesses} for r in records]

    def mark_won(self, digest: str, order: int) -> None:
        self.records[digest].order = order

    def mark_left(self, digest: str) -> None:
        if digest in self.records:
            self.records[digest].left = True

    def mark_back(self, digest: str) -> None:
        if digest in self.records:
            self.records[digest].left = False

    def rows(self) -> list[dict]:
        records = sorted(self.records.values(), key=lambda r: (r.order == 0, r.order, r.number))
        return [{"number": r.number, "guesses": r.guesses, "order": r.order, "status": r.status} for r in records]
