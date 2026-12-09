import threading
import time
from collections.abc import Callable

from env.config_file import load_json, load_stats, save_stats, update_json
from game.game import Game
from game.leaderboard import Leaderboard
from game.names import parse_name_command
from game.reconnect import parse_resume_command
from game.time_limit import MAX_MINUTES, SECONDS_PER_MINUTE
from game.rules import gen_id
from input.net.receive_loop import accept_loop, recv_loop
from interface.types import ALL, Addr, Channel, Event
from mysocket import MySocket, winsock
from mysocket.s12_local_ip import local_ipv4
from output import terminal_log
from output.net.net_sender import NetSender, send_event


TICK_SECONDS = 1
WATCH_PREFIX = "w"


class GameServer:
    def __init__(self) -> None:
        self.config = load_json()
        self.addr: Addr = ("0.0.0.0", int(self.config["port"]))
        self.game = Game(int(self.config["len"]), guess_delay=float(self.config["guess_delay"]),
                         time_limit=float(self.config["time_limit"]))
        self.game.board = Leaderboard(load_stats())
        self.out = NetSender(self.addr)
        self.lock = threading.RLock()
        self.target = ""
        self.local_ip = ""
        self.grace = float(self.config["reconnect_grace"])
        self.tokens: dict[str, str] = {}
        self.timers: dict[str, threading.Timer] = {}
        self.leaving: set[str] = set()
        self.replaced: set[Channel] = set()

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "on": self.game.on,
                "ans": self.game.ans,
                "winners": self.game.winners,
                "total": self.game.total,
                "connected": len(self.game.user),
                "rank": self.game.rank.rows(),
                "players": self.game.players(),
                "target": self.target,
                "time_limit": round(self.game.time_limit),
                "remaining": self.game.remaining(),
                "leaderboard": self.game.board.rows(),
            }

    # 主辦方強制結束本局 沒有進行中的局就回傳 False
    def force_end(self) -> bool:
        with self.lock:
            if not self.game.on:
                return False
            self.run(self.game.force_end)
        terminal_log.info("server", "round ended by host")
        return True

    # 踢出玩家 先送出通知再關掉連線 關線後 detach 會讓他離開遊戲 他可以馬上重新連線
    def kick(self, digest: str) -> bool:
        with self.lock:
            if digest in self.game.offline and digest in self.timers:
                self._expire_now(digest)
                return True
            channel = self.out.channel(digest)
            if channel is None:
                return False
            self.leaving.add(digest)
            self.out.send(digest, "kicked")
            outbox = self.out.remove(digest)
        outbox.flush()
        channel.close()
        terminal_log.info("server", "player kicked by host")
        return True

    # 主辦方讓所有人斷線 包含沒在看的裝置 每個人都可以馬上重新連線
    def kick_all(self) -> bool:
        with self.lock:
            digests = list(self.game.user)
        kicked_count = 0
        for digest in digests:
            if self.kick(digest):
                kicked_count = kicked_count + 1
        terminal_log.info("server", f"kicked {kicked_count} players")
        return kicked_count > 0

    # 主辦方清除累積排行 存檔並通知所有人
    def clear_leaderboard(self) -> bool:
        with self.lock:
            self.run(self.game.clear_board)
            save_stats(self.game.board.to_dict())
        terminal_log.info("server", "leaderboard cleared")
        return True

    # 設定下一局的時間限制 0 代表不限時 進行中的這局不受影響
    def set_time_limit(self, minutes: int) -> bool:
        if not 0 <= minutes <= MAX_MINUTES:
            return False
        with self.lock:
            self.game.time_limit = minutes * SECONDS_PER_MINUTE
        update_json({"time_limit": minutes * SECONDS_PER_MINUTE})
        terminal_log.info("server", f"time limit for next round: {minutes} min" if minutes else "next round has no time limit")
        return True

    # 每秒檢查一次時間 時間到時跟主辦方強制結束一樣
    def tick_forever(self) -> None:
        while True:
            time.sleep(TICK_SECONDS)
            self.run(self.game.tick)

    def set_target(self, target: str) -> None:
        with self.lock:
            self.target = target

    def deliver(self, events: list[Event]) -> None:
        for event in events:
            if event.to == ALL:
                self.out.broadcast(event.kind, event.info)
            else:
                self.out.send(event.to, event.kind, event.info)

    def run(self, action, *args) -> None:
        with self.lock:
            was_on = self.game.on
            events = action(*args)
            if self.game.on and not was_on:
                update_json({"ans": self.game.ans, "user": self.game.total, "is_start": True})
                terminal_log.info("server", f"round start, {self.game.total} players, answer {self.game.ans}")
            elif was_on and not self.game.on:
                update_json({"is_start": False})
                save_stats(self.game.board.to_dict())
                terminal_log.info("server", "round over")
            self.deliver(events)

    def on_message(self, digest: str, addr: Addr, text: str) -> bool:
        terminal_log.log_recv("server", self.addr, "client", addr, text)
        cmd = text.strip()
        if cmd.lower() == "q":
            with self.lock:
                self.leaving.add(digest)
                self.out.send(digest, "bye")
            return False
        name = parse_name_command(cmd)
        if name is not None:
            self.run(self.game.rename, digest, name)
        elif cmd.lower() == "j":
            self.run(self.game.enter, digest)
        elif cmd.lower() == "s":
            self.run(self.game.start, digest)
        elif cmd.lower() == "x":
            self.run(self.game.forfeit, digest)
        elif cmd.lower().startswith(WATCH_PREFIX) and cmd[len(WATCH_PREFIX):].isdigit():
            self.run(self.game.watch, digest, int(cmd[len(WATCH_PREFIX):]))
        else:
            self.run(self.game.guess, digest, cmd)
        return True

    # resumable 的連線會拿到重連 token 網頁玩家靠 cookie 認人 不需要 token
    def attach(self, channel: Channel, addr: Addr, resumable: bool = False) -> str | None:
        terminal_log.info("server", f"{addr[0]}:{addr[1]} > {self.addr[0]}:{self.addr[1]} connected")
        digest = gen_id()
        with self.lock:
            events = self.game.join(digest)
            if events is None:
                terminal_log.info("server", f"{addr[0]}:{addr[1]} duplicate within 1 second, ignored")
                send_event(channel, self.addr, addr, "duplicate", {})
                return None
            events[0].info["grace"] = self.grace
            if resumable:
                token = gen_id()
                self.tokens[token] = digest
                events[0].info["token"] = token
            self.out.add(digest, channel, addr)
            self.deliver(events)
        return digest

    # 連線結束 主動離開或被踢就馬上離開 意外斷線則保留位置 grace 秒
    def detach(self, digest: str, addr: Addr, keep_seat: bool = False, channel: Channel | None = None) -> None:
        with self.lock:
            if channel is not None and channel in self.replaced:
                self.replaced.discard(channel)
                return
            outbox = self.out.remove(digest)
            keep = keep_seat and self.grace > 0 and digest in self.game.user and digest not in self.leaving
            self.leaving.discard(digest)
        if outbox is not None:
            outbox.flush()
        if not keep:
            with self.lock:
                self._forget(digest)
                self.run(self.game.leave, digest)
            terminal_log.info("server", f"{addr[0]}:{addr[1]} disconnected")
            return
        with self.lock:
            self.run(self.game.suspend, digest)
            timer = threading.Timer(self.grace, lambda: self._expire(digest, timer))
            timer.daemon = True
            self.timers[digest] = timer
            timer.start()
        terminal_log.info("server", f"{addr[0]}:{addr[1]} disconnected, seat kept for {self.grace:g} s")

    def _expire(self, digest: str, timer: threading.Timer) -> None:
        with self.lock:
            if self.timers.get(digest) is timer:
                self._expire_now(digest)

    def _expire_now(self, digest: str) -> None:
        timer = self.timers.pop(digest, None)
        if timer is not None:
            timer.cancel()
        self._forget(digest)
        self.run(self.game.leave, digest)
        terminal_log.info("server", "a disconnected player did not come back in time")

    def _forget(self, digest: str) -> None:
        for token in [token for token, owner in self.tokens.items() if owner == digest]:
            del self.tokens[token]

    # 用重連 token 接回原本的位置 成功時這條連線改用舊的 digest 失敗就當新玩家
    def resume(self, digest: str, token: str) -> str:
        with self.lock:
            old = self.tokens.get(token)
            if old is None or old == digest or old not in self.game.user:
                self.out.send(digest, "resume_failed")
                return digest
            if old not in self.game.offline:
                self._take_over(old)
            self.out.rebind(digest, old)
            timer = self.timers.pop(old, None)
            if timer is not None:
                timer.cancel()
            self._forget(digest)
            self.run(self.game.leave, digest)
            events = self.game.restore(old)
            events[0].info["token"] = token
            self.deliver(events)
        terminal_log.info("server", "a disconnected player came back")
        return old

    # 舊連線 server 還沒發現已經斷了 關掉它並標記 讓它結束時不會把位置清掉
    def _take_over(self, old: str) -> None:
        stale = self.out.remove(old)
        if stale is not None:
            self.replaced.add(stale.conn)
            stale.conn.close()
        self.run(self.game.suspend, old)

    # web 玩家停止輪詢時由 WebPlayers 呼叫 位置一樣保留
    def suspend(self, digest: str) -> None:
        self.run(self.game.suspend, digest)

    def restore(self, digest: str) -> None:
        self.run(self.game.restore, digest)

    # 處理使用者功能
    def on_connect(self, conn: MySocket, addr: Addr) -> None:
        with conn:
            digest = self.attach(conn, addr, resumable=True)
            if digest is None:
                return
            seat = [digest]

            def handle(text: str) -> bool:
                token = parse_resume_command(text)
                if token is not None:
                    seat[0] = self.resume(seat[0], token)
                    return True
                return self.on_message(seat[0], addr, text)

            try:
                recv_loop(conn, handle)
            finally:
                self.detach(seat[0], addr, keep_seat=True, channel=conn)

    def serve(self, show: Callable[["GameServer"], None]) -> None:
        with winsock(), MySocket() as srv:
            srv.bind(*self.addr)
            srv.listen()
            self.local_ip = local_ipv4()
            self.target = f"{self.local_ip}:{self.addr[1]}"
            terminal_log.info("server", f"listening on {self.addr[0]}:{self.addr[1]} (Ctrl+C to stop)")
            threading.Thread(target=accept_loop, args=(srv, self.on_connect), daemon=True).start()
            threading.Thread(target=self.tick_forever, daemon=True).start()
            try:
                show(self)
            except KeyboardInterrupt:
                pass
            terminal_log.info("server", "stopped")

