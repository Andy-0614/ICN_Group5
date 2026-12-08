import threading
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from interface.types import Addr
from output.web.web_view import WebView
from server_side.web.local_player import LocalPlayer

if TYPE_CHECKING:
    from server_side.game_server import GameServer

STALE_SECONDS = 5
SWEEP_SECONDS = 1


# 網頁玩家停止輪詢 STALE_SECONDS 後標成斷線 再過 grace 秒沒回來才真的離開
class WebPlayers:
    def __init__(self, server: "GameServer", clock: Callable[[], float] = time.monotonic) -> None:
        self.server = server
        self.clock = clock
        self.views: dict[str, WebView] = {}
        self.last_seen: dict[str, float] = {}
        self.suspended: set[str] = set()
        self.lock = threading.Lock()

    def view_for(self, sid: str, addr: Addr) -> WebView:
        with self.lock:
            self.last_seen[sid] = self.clock()
            view = self.views.get(sid)
            if view is None:
                view = self.views[sid] = WebView(LocalPlayer(self.server, addr))
                created = True
            else:
                created = False
                came_back = sid in self.suspended
                self.suspended.discard(sid)
        if created:
            view.session.connect()
        elif came_back and view.session.digest is not None:
            self.server.restore(view.session.digest)
        return view

    # 主動離開或超過保留時間 關掉連線並移除畫面
    def leave(self, sid: str) -> None:
        with self.lock:
            view = self.views.pop(sid, None)
            self.last_seen.pop(sid, None)
            self.suspended.discard(sid)
        if view is not None:
            view.session.close()

    def sweep(self) -> None:
        now = self.clock()
        with self.lock:
            idle = {sid: now - seen for sid, seen in self.last_seen.items()}
        for sid, seconds in idle.items():
            if seconds > STALE_SECONDS + self.server.grace:
                self.leave(sid)
            elif seconds > STALE_SECONDS:
                self._suspend(sid)

    def _suspend(self, sid: str) -> None:
        with self.lock:
            view = self.views.get(sid)
            if view is None or sid in self.suspended:
                return
            self.suspended.add(sid)
        if view.session.digest is not None:
            self.server.suspend(view.session.digest)

    def sweep_forever(self) -> None:
        while True:
            time.sleep(SWEEP_SECONDS)
            self.sweep()
