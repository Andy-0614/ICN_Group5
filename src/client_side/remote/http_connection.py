import http.cookiejar
import json
import threading
import time
import urllib.request
from collections.abc import Callable
from urllib.parse import urlsplit

from interface.messages import render_kind
from interface.protocol import decode
from interface.types import Addr
from output.terminal_log import fmt_recv, fmt_send

POLL_SECONDS = 0.3
REQUEST_TIMEOUT = 10
GIVE_UP_SECONDS = 3
NOTICE_AFTER_SECONDS = 1
QUIT_WAIT_SECONDS = 2
DEFAULT_PORTS = {"https": 443, "http": 80}
HEADERS = {"ngrok-skip-browser-warning": "1", "User-Agent": "1A2B-client", "Content-Type": "application/json"}


class HttpConnection:
    def __init__(self, url: str,
                 on_log: Callable[[str], None] = lambda _: None,
                 on_event: Callable[[str, dict], None] = lambda *_: None,
                 on_closed: Callable[[], None] = lambda: None) -> None:
        self.url = url.rstrip("/")
        parts = urlsplit(self.url)
        self.server: Addr = (parts.hostname or "", parts.port or DEFAULT_PORTS.get(parts.scheme, 0))
        self.me: Addr = ("web", 0)
        self.on_log = on_log
        self.on_event = on_event
        self.on_closed = on_closed
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.closed = threading.Event()
        self.quitting = threading.Event()
        self.lock = threading.Lock()
        self.next_event = 0
        self.grace = 0.0

    def connect(self) -> None:
        try:
            self._request("/")
            self._pull()
        except (OSError, ValueError, KeyError) as error:
            raise ConnectionError(f"cannot connect to {self.url}") from error
        threading.Thread(target=self._receive, daemon=True).start()

    def send(self, text: str) -> bool:
        if self.closed.is_set():
            return False
        text = text.strip()
        if not text:
            return True
        is_quit = text.lower() == "q"
        if is_quit:
            self.quitting.set()
        try:
            self._request("/send", {"text": text})
        except OSError:
            return False
        self.on_log(fmt_send("client", self.me, "server", self.server, text))
        if is_quit:
            self.closed.wait(QUIT_WAIT_SECONDS)
            return False
        return True

    def close(self) -> None:
        with self.lock:
            self.closed.set()
        try:
            self._request("/leave", {})
        except OSError:
            pass

    # 連不上時持續重試 server 保留位置多久就試多久 cookie 不變所以回來就是原本的玩家
    def _receive(self) -> None:
        failing_since = 0.0
        warned = False
        while not self.closed.wait(POLL_SECONDS):
            with self.lock:
                if self.closed.is_set():
                    break
                try:
                    finished = self._pull()
                    if warned:
                        self.on_event("reconnected", {})
                    failing_since, warned = 0.0, False
                except (OSError, ValueError, KeyError):
                    now = time.monotonic()
                    failing_since = failing_since or now
                    limit = max(self.grace, GIVE_UP_SECONDS)
                    finished = now - failing_since >= limit
                    if not warned and not finished and now - failing_since >= NOTICE_AFTER_SECONDS:
                        warned = True
                        self.on_event("reconnecting", {"seconds": round(limit - (now - failing_since))})
            if finished:
                break
        self.closed.set()
        self.on_closed()

    def _pull(self) -> bool:
        data = json.loads(self._request(f"/events?since={self.next_event}"))
        for text in data["events"]:
            self._handle(text)
        self.next_event = data["next"]
        return bool(data["closed"])

    def _handle(self, text: str) -> None:
        kind, info = decode(text)
        if "grace" in info:
            self.grace = float(info["grace"])
        self.on_log(fmt_recv("client", self.me, "server", self.server, render_kind(kind, info)))
        self.on_event(kind, info)

    def _request(self, path: str, body: dict | None = None) -> bytes:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.url + path, data=data, headers=HEADERS)
        with self.opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            return response.read()
