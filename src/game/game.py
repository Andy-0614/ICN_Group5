import math
import time
from collections.abc import Callable

from game.names import NAME_MAX, name_error
from game.leaderboard import LOBBY_ROWS, Leaderboard
from game.rank import Rank
from game.rules import DIGITS, check, gen_ans, is_result
from game.time_limit import WARNING_SECONDS
from interface.types import ALL, Event

MIN_LENGTH, MAX_LENGTH = 1, len(DIGITS)


class Game:
    def __init__(self, length: int, make_ans: Callable[[int], str] = gen_ans, guess_delay: float = 0,
                 clock: Callable[[], float] = time.monotonic, time_limit: float = 0) -> None:
        if not MIN_LENGTH <= length <= MAX_LENGTH:
            raise ValueError(f"len must be {MIN_LENGTH} ~ {MAX_LENGTH}, got {length}")
        self.length = length
        self.guess_delay = guess_delay
        self.clock = clock
        # time_limit 是下一局的秒數 0 代表不限時 本局開始時才複製到 round_limit
        self.time_limit = time_limit
        self.board = Leaderboard()
        self.round_limit = 0.0
        self.deadline = 0.0
        self.warned = False
        self.last_guess: dict[str, float] = {}
        self.make_ans = make_ans
        self.user: dict[str, int] = {}
        self.names: dict[str, str] = {}
        self.offline: set[str] = set()
        self.entered: set[str] = set()
        # 沒在猜的人正在看哪個編號的紀錄 0 代表還沒選
        self.watching: dict[str, int] = {}
        self.ready: set[str] = set()
        self.playing: set[str] = set()
        self.on = False
        self.ans = ""
        self.winners = 0
        self.first = 0
        self.first_name = ""
        self.total = 0
        self.rank = Rank()

    # 新增使用者
    def join(self, digest: str) -> list[Event] | None:
        if digest in self.user:
            return None
        self.user[digest] = 0
        events = [Event(digest, "welcome", {"length": self.length, "on": self.on}), self._lobby(),
                  self.board_event(digest)]
        if self.on:
            self.watching[digest] = 0
            events.append(self._watch_event(digest))
        return events

    # 使用者離開
    def leave(self, digest: str) -> list[Event]:
        self.user.pop(digest, None)
        self.names.pop(digest, None)
        self.offline.discard(digest)
        self.watching.pop(digest, None)
        self.entered.discard(digest)
        self.ready.discard(digest)
        self.playing.discard(digest)
        self.rank.mark_left(digest)
        return [self._lobby()] + self._watch_events() + self._check_round_end() + self._start_if_all_ready()

    def forfeit(self, digest: str) -> list[Event]:
        if digest not in self.playing:
            return [Event(digest, "not_playing")]
        self.playing.discard(digest)
        self.user[digest] = 0
        self.rank.mark_left(digest)
        self.watching.setdefault(digest, 0)
        return [Event(digest, "forfeit")] + self._watch_events() + self._check_round_end()

    def enter(self, digest: str) -> list[Event]:
        if self.on:
            return self._join_running_round(digest)
        self.entered.add(digest)
        return [Event(digest, "entered"), self._lobby()]

    # 遊戲進行中按進入遊戲就直接加入這場 退出過的人回來時號碼與猜測次數接續
    def _join_running_round(self, digest: str) -> list[Event]:
        if digest in self.playing:
            return [Event(digest, "already_playing")]
        if self.rank.has_won(digest):
            return [Event(digest, "already_won")]
        rejoin = self.rank.has(digest)
        if rejoin:
            self.user[digest] = self.rank.rejoin(digest)
        else:
            self.total += 1
            self.user[digest] = self.total
            self.rank.add(digest, self.total, self.names.get(digest, ""))
        self.playing.add(digest)
        self.watching.pop(digest, None)
        info = {"number": self.user[digest], "total": self.total, "length": self.length,
                "winners": self.winners, "first": self.first, "first_name": self.first_name, "rejoin": rejoin,
                "remaining": self.remaining()}
        return [Event(ALL, "player_joined", {"number": self.user[digest], "total": self.total}),
                Event(digest, "joined", info)] + self._watch_events()

    def start(self, digest: str) -> list[Event]:
        if self.on:
            return [Event(digest, "busy")]
        if digest not in self.entered:
            return [Event(digest, "not_entered")]
        if digest in self.ready:
            self.ready.discard(digest)
            return [Event(digest, "unready"), self._lobby()]
        self.ready.add(digest)
        return [Event(digest, "ready"), self._lobby()] + self._start_if_all_ready()

    # 已進入遊戲的人都準備好就開局 沒進入的人留在大廳旁觀
    def _start_if_all_ready(self) -> list[Event]:
        if self.on or not self.entered or self.ready != self.entered:
            return []
        players = [d for d in self.user if d in self.entered]
        for d in self.user:
            self.user[d] = 0
        for number, d in enumerate(players, start=1):
            self.user[d] = number
        self.entered.clear()
        self.ready.clear()
        self.last_guess.clear()
        self.playing = set(players)
        self.watching = {d: 0 for d in self.user if d not in self.playing}
        self.on = True
        self.ans = self.make_ans(self.length)
        self.winners = 0
        self.first = 0
        self.first_name = ""
        self.total = len(players)
        self.rank.reset({d: self.user[d] for d in players}, self.names)
        self.round_limit = self.time_limit
        self.deadline = self.clock() + self.round_limit if self.round_limit else 0.0
        self.warned = False
        return [Event(d, "start", {"number": self.user[d], "total": self.total, "length": self.length,
                                   "remaining": self.remaining()})
                for d in players] + [self._lobby()] + self._watch_events()

    # 本局剩下幾秒 不限時或沒有進行中的局回傳 0
    def remaining(self) -> int:
        if not self.on or not self.deadline:
            return 0
        return max(1, math.ceil(self.deadline - self.clock()))

    # server 每秒呼叫一次 剩一分鐘時提醒還在猜的人 時間到就結束本局
    def tick(self) -> list[Event]:
        if not self.on or not self.deadline:
            return []
        left = self.deadline - self.clock()
        if left <= 0:
            return self.force_end("round_timeout")
        if left <= WARNING_SECONDS and not self.warned and self.round_limit > WARNING_SECONDS:
            self.warned = True
            return [Event(d, "time_warning", {"seconds": math.ceil(left)}) for d in self.playing]
        return []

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
            if not self.first:
                self.first, self.first_name = self.user[digest], self.names.get(digest, "")
            self.watching.setdefault(digest, 0)
            events.append(Event(digest, "win"))
            events.append(Event(ALL, "someone_won", {"number": self.user[digest], "name": self.names.get(digest, ""),
                                                     "winners": self.winners, "first": self.first,
                                                     "first_name": self.first_name, "total": self.total}))
            events += self._check_round_end()
        if is_result(result) and self.on:
            events += self._watch_events()
        return events

    def _cooldown_left(self, digest: str) -> float:
        last = self.last_guess.get(digest)
        return 0 if last is None else self.guess_delay - (self.clock() - last)

    def _lobby(self) -> Event:
        return Event(ALL, "lobby", {"entered": len(self.entered), "ready": len(self.ready), "connected": len(self.user),
                                    "on": self.on})

    def _check_round_end(self) -> list[Event]:
        if self.on and not self.playing:
            return self._end_round("round_end")
        return []

    # 主辦方強制結束或時間到 還在猜的人記成未猜完
    def force_end(self, kind: str = "round_stopped") -> list[Event]:
        if not self.on:
            return []
        for digest in self.playing:
            self.rank.mark_unfinished(digest)
        self.playing.clear()
        return self._end_round(kind)

    def _end_round(self, kind: str) -> list[Event]:
        self.on = False
        self.deadline = 0.0
        self.board.record_round(self.rank.all())
        return [Event(ALL, kind, {"winners": self.winners, "ans": self.ans, "total": self.total}),
                self.board_event()] + self._watch_everyone()

    # 沒在猜的人可以看別人的紀錄 猜完或退出的人才能看 不然會洩漏提示
    def watch(self, digest: str, number: int) -> list[Event]:
        if digest in self.playing:
            return [Event(digest, "cannot_watch")]
        self.watching[digest] = number
        return [self._watch_event(digest)]

    def _watch_event(self, digest: str) -> Event:
        number = self.watching.get(digest, 0)
        return Event(digest, "watch", {"number": number, "history": list(self.rank.history_of(number)),
                                       "players": self.rank.players()})

    def _watch_events(self) -> list[Event]:
        return [self._watch_event(digest) for digest in self.watching if digest in self.user]

    # 這一場結束 所有人都能回頭看大家的猜測過程
    def _watch_everyone(self) -> list[Event]:
        for digest in self.user:
            self.watching.setdefault(digest, 0)
        return self._watch_events()

    # 大廳顯示的累積排行 只送前幾名
    def board_event(self, to: str = ALL) -> Event:
        return Event(to, "leaderboard", {"rows": self.board.rows(LOBBY_ROWS)})

    def clear_board(self) -> list[Event]:
        self.board.clear()
        return [self.board_event()]

    # 斷線保留位置 在大廳會取消進入與準備 免得擋住別人開局 遊戲中的位置原封不動
    def suspend(self, digest: str) -> list[Event]:
        if digest not in self.user or digest in self.offline:
            return []
        self.offline.add(digest)
        if digest not in self.entered:
            return []
        self.entered.discard(digest)
        self.ready.discard(digest)
        return [self._lobby()] + self._start_if_all_ready()

    def restore(self, digest: str) -> list[Event]:
        if digest not in self.offline:
            return []
        self.offline.discard(digest)
        events = [Event(digest, "resumed", self._seat(digest)), self._lobby()]
        if digest in self.watching:
            events.append(self._watch_event(digest))
        return events

    # 重新連線時給 client 的完整狀態
    def _seat(self, digest: str) -> dict:
        in_round = self.on and (digest in self.playing or self.rank.has_won(digest))
        return {"number": self.user[digest] if in_round else 0, "name": self.names.get(digest, ""), "on": self.on,
                "length": self.length, "total": self.total, "winners": self.winners, "first": self.first,
                "first_name": self.first_name, "won": in_round and self.rank.has_won(digest),
                "remaining": self.remaining(),
                "entered": digest in self.entered, "ready": digest in self.ready}

    # 改名 參加這一場的人要等本場結束 空字串代表清除名字
    def rename(self, digest: str, name: str) -> list[Event]:
        if self.on and self.rank.has(digest):
            return [Event(digest, "name_locked")]
        error = name_error(name, [other for d, other in self.names.items() if d != digest])
        if error:
            return [Event(digest, error, {"name": name, "max": NAME_MAX})]
        if name:
            self.names[digest] = name
        else:
            self.names.pop(digest, None)
        return [Event(digest, "named", {"name": name})]

    # 給監控頁的連線玩家清單 依連線順序
    def players(self) -> list[dict]:
        return [{"id": digest, "number": number, "name": self.names.get(digest, ""),
                 "status": self._player_status(digest)} for digest, number in self.user.items()]

    def _player_status(self, digest: str) -> str:
        if digest in self.offline:
            return "offline"
        if self.on and digest in self.playing:
            return "playing"
        if self.on and self.rank.has_won(digest):
            return "won"
        if self.on and self.rank.has(digest):
            return "forfeit"
        if digest in self.ready:
            return "ready"
        return "entered" if digest in self.entered else "lobby"
