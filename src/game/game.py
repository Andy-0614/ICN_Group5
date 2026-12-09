import math
import time
from collections.abc import Callable

from game.rank import Rank
from game.rules import DIGITS, check, gen_ans, is_result
from interface.types import ALL, Event

MIN_LENGTH, MAX_LENGTH = 1, len(DIGITS)


class Game:
    def __init__(self, length: int, make_ans: Callable[[int], str] = gen_ans, guess_delay: float = 0,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not MIN_LENGTH <= length <= MAX_LENGTH:
            raise ValueError(f"len must be {MIN_LENGTH} ~ {MAX_LENGTH}, got {length}")
        self.length = length
        self.guess_delay = guess_delay
        self.clock = clock
        self.last_guess: dict[str, float] = {}
        self.make_ans = make_ans
        self.user: dict[str, int] = {}
        self.quit: dict[str, int] = {}
        self.watching: dict[str, int] = {}
        self.ready: set[str] = set()
        self.playing: set[str] = set()
        self.on = False
        self.ans = ""
        self.winners = 0
        self.first = 0
        self.total = 0
        self.rank = Rank()

    # 新增使用者
    def join(self, digest: str) -> list[Event] | None:
        if digest in self.user:
            return None
        self.user[digest] = 0
        events = [Event(digest, "welcome", {"length": self.length, "on": self.on}), self._lobby()]
        if self.on:
            self.watching[digest] = 0
            events.append(self._watch_event(digest))
        return events

    # 使用者離開
    def leave(self, digest: str) -> list[Event]:
        self.user.pop(digest, None)
        self.quit.pop(digest, None)
        self.watching.pop(digest, None)
        self.ready.discard(digest)
        self.playing.discard(digest)
        self.rank.mark_left(digest)
        return [self._lobby()] + self._watch_events() + self._check_round_end() + self._start_if_all_ready()

    def forfeit(self, digest: str) -> list[Event]:
        if digest not in self.playing:
            return [Event(digest, "not_playing")]
        self.playing.discard(digest)
        self.quit[digest] = self.user[digest]
        self.user[digest] = 0
        self.rank.mark_left(digest)
        self.watching.setdefault(digest, 0)
        return [Event(digest, "forfeit")] + self._watch_events() + self._check_round_end()

    # 退出這一場的人 在這一場結束前可以回來 編號 紀錄都照舊
    def rejoin(self, digest: str) -> list[Event]:
        if not self.on or digest not in self.quit:
            return [Event(digest, "cannot_rejoin")]
        self.user[digest] = self.quit.pop(digest)
        self.playing.add(digest)
        self.rank.mark_back(digest)
        self.watching.pop(digest, None)
        return [Event(digest, "rejoin", {"number": self.user[digest], "total": self.total, "length": self.length,
                                         "winners": self.winners, "first": self.first})] + self._watch_events()

    # 沒在猜的人 可以看某位玩家的猜測過程 之後有新猜測會自動更新
    def watch(self, digest: str, number: int) -> list[Event]:
        if digest in self.playing:
            return [Event(digest, "cannot_watch")]
        self.watching[digest] = number
        return [self._watch_event(digest)]

    def _watch_event(self, digest: str) -> Event:
        number = self.watching.get(digest, 0)
        return Event(digest, "watch", {"number": number, "history": list(self.rank.history_of(number)),
                                       "players": self.rank.players()})

    # 這一場結束後 所有人都能看大家的猜測過程
    def _watch_everyone(self) -> list[Event]:
        for digest in self.user:
            self.watching.setdefault(digest, 0)
        return self._watch_events()

    def _watch_events(self) -> list[Event]:
        return [self._watch_event(digest) for digest in self.watching]

    # 伺服器強制結束這一場 所有人回到準備畫面
    def stop(self) -> list[Event]:
        if not self.on:
            return []
        self.on = False
        self.playing.clear()
        self.quit.clear()
        return [Event(ALL, "stopped", {"winners": self.winners, "ans": self.ans, "total": self.total}),
                self._lobby()] + self._watch_everyone()

    def start(self, digest: str) -> list[Event]:
        if self.on:
            return [Event(digest, "busy")]
        if digest in self.ready:
            self.ready.discard(digest)
            return [Event(digest, "unready"), self._lobby()]
        self.ready.add(digest)
        return [Event(digest, "ready"), self._lobby()] + self._start_if_all_ready()

    def _start_if_all_ready(self) -> list[Event]:
        if self.on or not self.user or self.ready != set(self.user):
            return []
        for number, d in enumerate(self.user, start=1):
            self.user[d] = number
        self.ready.clear()
        self.quit.clear()
        self.watching.clear()
        self.last_guess.clear()
        self.playing = set(self.user)
        self.on = True
        self.ans = self.make_ans(self.length)
        self.winners = 0
        self.first = 0
        self.total = len(self.user)
        self.rank.reset(self.user)
        return [Event(d, "start", {"number": n, "total": self.total, "length": self.length})
                for d, n in self.user.items()]

    def guess(self, digest: str, val: str) -> list[Event]:
        if not self.on:
            return [Event(digest, "not_started")]
        if self.user.get(digest, 0) == 0:
            return [Event(digest, "not_joined")]
        if digest not in self.playing:
            return [Event(digest, "already_won")]

        result = check(val, self.ans, self.length)
        if is_result(result):
            wait = self._cooldown_left(digest)
            if wait > 0:
                return [Event(digest, "too_fast", {"wait": math.ceil(wait)})]
            self.last_guess[digest] = self.clock()
        events = [Event(digest, "result", {"guess": val, "result": result})]
        if is_result(result):
            self.rank.add_guess(digest, val, result)
        if result == f"{self.length}A0B":
            self.playing.discard(digest)
            self.winners += 1
            self.rank.mark_won(digest, self.winners)
            self.first = self.first or self.user[digest]
            self.watching.setdefault(digest, 0)
            events.append(Event(digest, "win"))
            events.append(Event(ALL, "someone_won", {"number": self.user[digest], "winners": self.winners,
                                                     "first": self.first, "total": self.total}))
            events += self._check_round_end()
        if is_result(result) and self.on:
            events += self._watch_events()
        return events

    def _cooldown_left(self, digest: str) -> float:
        last = self.last_guess.get(digest)
        return 0 if last is None else self.guess_delay - (self.clock() - last)

    def _lobby(self) -> Event:
        return Event(ALL, "lobby", {"ready": len(self.ready), "connected": len(self.user)})

    def _check_round_end(self) -> list[Event]:
        if self.on and not self.playing:
            self.on = False
            self.quit.clear()
            return [Event(ALL, "round_end", {"winners": self.winners, "ans": self.ans, "total": self.total})] \
                + self._watch_everyone()
        return []
