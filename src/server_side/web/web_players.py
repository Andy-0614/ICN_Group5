import threading
import time
from typing import TYPE_CHECKING

from interface.types import Addr
from output.web.web_view import WebView
from server_side.web.local_player import LocalPlayer

if TYPE_CHECKING:
    from server_side.game_server import GameServer

IDLE_SECONDS = 300
SWEEP_SECONDS = 10


class WebPlayers:
    def __init__(self, server: "GameServer") -> None:
        self.server = server
        self.views: dict[str, WebView] = {}
        self.last_seen: dict[str, float] = {}
        self.lock = threading.Lock()

    def view_for(self, sid: str, addr: Addr) -> WebView:
        with self.lock:
            self.last_seen[sid] = time.monotonic()
            view = self.views.get(sid)
            if view is not None:
                return view
            view = self.views[sid] = WebView(LocalPlayer(self.server, addr))
        view.session.connect()
        return view

    def leave(self, sid: str) -> None:
        with self.lock:
            view = self.views.pop(sid, None)
            self.last_seen.pop(sid, None)
        if view is not None:
            view.session.close()

    def sweep_forever(self) -> None:
        while True:
            time.sleep(SWEEP_SECONDS)
            now = time.monotonic()
            with self.lock:
                idle = [sid for sid, seen in self.last_seen.items() if now - seen > IDLE_SECONDS]
            for sid in idle:
                self.leave(sid)
