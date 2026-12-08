import threading
from collections.abc import Callable

from env.config_file import load_json, update_json
from game.game import Game
from game.names import parse_name_command
from game.rules import gen_id
from input.net.receive_loop import accept_loop, recv_loop
from interface.types import ALL, Addr, Channel, Event
from mysocket import MySocket, winsock
from mysocket.s12_local_ip import local_ipv4
from output import terminal_log
from output.net.net_sender import NetSender, send_event


class GameServer:
    def __init__(self) -> None:
        self.config = load_json()
        self.addr: Addr = ("0.0.0.0", int(self.config["port"]))
        self.game = Game(int(self.config["len"]), guess_delay=float(self.config["guess_delay"]))
        self.out = NetSender(self.addr)
        self.lock = threading.RLock()
        self.target = ""
        self.local_ip = ""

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
            channel = self.out.channel(digest)
            if channel is None:
                return False
            self.out.send(digest, "kicked")
            outbox = self.out.remove(digest)
        outbox.flush()
        channel.close()
        terminal_log.info("server", "player kicked by host")
        return True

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
                terminal_log.info("server", "round over")
            self.deliver(events)

    def on_message(self, digest: str, addr: Addr, text: str) -> bool:
        terminal_log.log_recv("server", self.addr, "client", addr, text)
        cmd = text.strip()
        if cmd.lower() == "q":
            with self.lock:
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
        else:
            self.run(self.game.guess, digest, cmd)
        return True

    def attach(self, channel: Channel, addr: Addr) -> str | None:
        terminal_log.info("server", f"{addr[0]}:{addr[1]} > {self.addr[0]}:{self.addr[1]} connected")
        digest = gen_id()
        with self.lock:
            events = self.game.join(digest)
            if events is None:
                terminal_log.info("server", f"{addr[0]}:{addr[1]} duplicate within 1 second, ignored")
                send_event(channel, self.addr, addr, "duplicate", {})
                return None
            self.out.add(digest, channel, addr)
            self.deliver(events)
        return digest

    def detach(self, digest: str, addr: Addr) -> None:
        with self.lock:
            outbox = self.out.remove(digest)
        if outbox is not None:
            outbox.flush()
        self.run(self.game.leave, digest)
        terminal_log.info("server", f"{addr[0]}:{addr[1]} disconnected")

    # 處理使用者功能
    def on_connect(self, conn: MySocket, addr: Addr) -> None:
        with conn:
            digest = self.attach(conn, addr)
            if digest is None:
                return
            try:
                recv_loop(conn, lambda text: self.on_message(digest, addr, text))
            finally:
                self.detach(digest, addr)

    def serve(self, show: Callable[["GameServer"], None]) -> None:
        with winsock(), MySocket() as srv:
            srv.bind(*self.addr)
            srv.listen()
            self.local_ip = local_ipv4()
            self.target = f"{self.local_ip}:{self.addr[1]}"
            terminal_log.info("server", f"listening on {self.addr[0]}:{self.addr[1]} (Ctrl+C to stop)")
            threading.Thread(target=accept_loop, args=(srv, self.on_connect), daemon=True).start()
            try:
                show(self)
            except KeyboardInterrupt:
                pass
            terminal_log.info("server", "stopped")

