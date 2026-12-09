from dataclasses import asdict, dataclass

from game.names import name_key
from game.rank import PlayerRecord

LOBBY_ROWS = 5
MONITOR_ROWS = 20
AVERAGE_DIGITS = 1


@dataclass
class Score:
    name: str
    played: int = 0
    solved: int = 0
    guesses: int = 0
    best: int = 0

    @property
    def average(self) -> float:
        return round(self.guesses / self.solved, AVERAGE_DIGITS) if self.solved else 0.0

    # 排序：猜對場數多的在前 再比平均次數少 再比最佳成績少
    def sort_key(self) -> tuple:
        return -self.solved, self.average if self.solved else float("inf"), self.best or float("inf"), name_key(self.name)


# 累積排行 用名字（大小寫不分）當 key 沒取名的人不記錄
class Leaderboard:
    def __init__(self, data: dict | None = None) -> None:
        self.scores: dict[str, Score] = {}
        for item in (data or {}).get("players", []):
            score = Score(**{key: item[key] for key in ("name", "played", "solved", "guesses", "best")})
            self.scores[name_key(score.name)] = score

    def record_round(self, records: list[PlayerRecord]) -> None:
        for record in records:
            if not record.name:
                continue
            score = self.scores.setdefault(name_key(record.name), Score(record.name))
            score.name = record.name
            score.played += 1
            if record.order:
                score.solved += 1
                score.guesses += record.guesses
                score.best = min(score.best, record.guesses) if score.best else record.guesses

    def clear(self) -> None:
        self.scores.clear()

    def rows(self, limit: int = MONITOR_ROWS) -> list[dict]:
        ranked = sorted(self.scores.values(), key=Score.sort_key)[:limit]
        return [{"place": place, "name": s.name, "played": s.played, "solved": s.solved,
                 "average": s.average, "best": s.best} for place, s in enumerate(ranked, start=1)]

    def to_dict(self) -> dict:
        return {"players": [asdict(score) for score in self.scores.values()]}
