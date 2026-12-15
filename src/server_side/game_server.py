import threading
import time
from collections.abc import Callable

from env.config_file import load_json, load_stats, save_stats, update_json
from env.net_config import TCP, UDP, load_net_config, parse_mode, save_net_config
from game.game import Game
from game.leaderboard import Leaderboard
from game.names import parse_name_command
from game.net_delay import LINK_RATE_MBPS, DelayBoard
from game.reconnect import parse_resume_command
from game.time_limit import MAX_MINUTES, SECONDS_PER_MINUTE
from game.rules import gen_id
from input.net.receive_loop import accept_loop, recv_loop
from interface.protocol import PING_KIND, PING_SECONDS, UDP_IDLE_SECONDS, parse_pong
from interface.types import ALL, Addr, Channel, Event
from mysocket import MySocket, winsock
from mysocket.s00_constants import INADDR_ANY, LENGTH_PREFIX_SIZE, UDP_HEADER_SIZE
from mysocket.s12_local_ip import local_ipv4
from output import terminal_log
from output.net.net_sender import NetSender, send_event
from server_side.udp_listener import UdpListener


TICK_SECONDS = 1
WATCH_PREFIX = "w"


class GameServer:
    def __init__(self) -> None:
        self.config = load_json()
        self.addr: Addr = (INADDR_ANY, int(self.config["port"]))
        self.game = Game(int(self.config["len"]), guess_delay=float(self.config["guess_delay"]),
                         time_limit=float(self.config["time_limit"]))
        self.game.board = Leaderboard(load_stats())
        self.net = load_net_config()
        self.mode: str = self.net["mode"]
        self.delays = DelayBoard()
        self.out = NetSender(self.addr, self.delays.record_sent, self._overhead())
        self.listener: MySocket | None = None
        self.udp: UdpListener | None = None
        self.lock = threading.RLock()
        self.target = ""
        self.local_ip = ""
        self.grace = float(self.config["reconnect_grace"])
        self.tokens: dict[str, str] = {}
        self.timers: dict[str, threading.Timer] = {}
        self.leaving: set[str] = set()
        self.replaced: set[Channel] = set()

    # 每則訊息在線路上多出來的 bytes TCP 是長度欄位 UDP 是 UDP 標頭
    def _overhead(self) -> int:
        return UDP_HEADER_SIZE if self.mode == UDP else LENGTH_PREFIX_SIZE

    # 玩家列加上網路數字 只附 ICN_config.json 的 display 裡開啟的變數
    def _players(self) -> list[dict]:
        players = self.game.players()
        show = {key for key, on in self.net["display"].items() if on}
        return [player | {"delay": self.delays.view(player["id"], show)} for player in players]

    def net_info(self) -> dict:
        return {"mode": self.mode,
                "linkRateMbps": LINK_RATE_MBPS, "pingSeconds": PING_SECONDS, "port": self.addr[1]}

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "net": self.net_info(),
                "on": self.game.on,
                "ans": self.game.ans,
                "winners": self.game.winners,
                "total": self.game.total,
                "connected": len(self.game.user),
                "rank": self.game.rank.rows(),
                "players": self._players(),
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
        kicked_count = sum(map(self.kick, digests))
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

    # 切換 TCP 與 UDP 先通知所有 socket 玩家並關線 再換監聽 玩家用新的協定重新連線
    def set_mode(self, mode: str) -> bool:
        mode = parse_mode(mode) or ""
        with self.lock:
            if not mode or mode == self.mode or self.listener is None:
                return False
            for digest in self.out.pingable_digests():
                self.out.send(digest, "mode_changed", {"mode": mode})
                self.leaving.add(digest)
            outboxes = [self.out.remove(digest) for digest in self.out.pingable_digests() if digest in self.out.conns]
        for outbox in outboxes:
            if outbox is not None:
                outbox.flush()
                outbox.conn.close()
        self._close_listener()
        with self.lock:
            self.mode = mode
            self.out.overhead = self._overhead()
            self.net = save_net_config({"mode": mode})
        self._open_listener()
        terminal_log.info("server", f"mode switched to {mode}")
        return True

    # 每秒檢查一次時間 時間到時跟主辦方強制結束一樣 每 pingSeconds 秒量一次 RTT
    def tick_forever(self) -> None:
        ticks = 0
        while True:
            time.sleep(TICK_SECONDS)
            ticks += TICK_SECONDS
            self.run(self.game.tick)
            if ticks >= PING_SECONDS:
                ticks = 0
                self.ping_all()

    def ping_all(self) -> None:
        with self.lock:
            for digest in self.out.pingable_digests():
                self.out.send(digest, PING_KIND, {"n": self.delays.ping_sent(digest)})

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
        pong = parse_pong(text)
        if pong is not None:
            self.delays.pong(digest, pong)
            return True
        started = time.perf_counter()
        try:
            return self._handle_command(digest, addr, text)
        finally:
            self.delays.record_proc(digest, time.perf_counter() - started)

    def _handle_command(self, digest: str, addr: Addr, text: str) -> bool:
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
    def attach(self, channel: Channel, addr: Addr, resumable: bool = False, pingable: bool = False) -> str | None:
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
            self.out.add(digest, channel, addr, pingable)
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
            if not keep:
                self.delays.forget(digest)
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
        self.delays.forget(digest)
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
            self.delays.forget(digest)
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
    def on_connect(self, conn: Channel, addr: Addr) -> None:
        with conn:
            digest = self.attach(conn, addr, resumable=True, pingable=True)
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

    # 依目前的 mode 開監聽 TCP 用 listen 與 accept UDP 用 recvfrom 把每個地址當一條連線
    def _open_listener(self) -> None:
        is_udp = self.mode == UDP
        sock = MySocket(udp=is_udp)
        sock.bind(*self.addr)
        if is_udp:
            self.udp = UdpListener(sock, self.on_connect, UDP_IDLE_SECONDS)
            threading.Thread(target=self.udp.run, daemon=True).start()
        else:
            sock.listen()
            threading.Thread(target=accept_loop, args=(sock, self.on_connect), daemon=True).start()
        self.listener = sock
        terminal_log.info("server", f"listening on {self.mode} {self.addr[0]}:{self.addr[1]} (Ctrl+C to stop)")

    def _close_listener(self) -> None:
        if self.udp is not None:
            self.udp.close_all()
            self.udp = None
        if self.listener is not None:
            self.listener.close()
            self.listener = None

    def serve(self, show: Callable[[GameServer], None]) -> None:
        with winsock():
            self._open_listener()
            self.local_ip = local_ipv4()
            self.target = f"{self.local_ip}:{self.addr[1]}"
            threading.Thread(target=self.tick_forever, daemon=True).start()
            try:
                show(self)
            except KeyboardInterrupt:
                pass
            self._close_listener()
            terminal_log.info("server", "stopped")
