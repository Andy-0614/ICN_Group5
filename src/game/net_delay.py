"""Network numbers per player, taken from the ICN course slides (Chapter_{n}, page {m}).
每位玩家的網路數字，取自計網概課程投影片（Chapter_{n} 第 {m} 頁）。

Keys follow ch{n}_p{m}_{name} / 變數格式 ch{章}_p{頁}_{名稱}:
ch1_p55_dproc, ch1_p55_dqueue, ch1_p56_dtrans, ch1_p56_dprop, ch1_p56_dtotal  dnodal = dproc + dqueue + dtrans + dprop (ms)
ch1_p60_intensity   traffic intensity La/R / 流量強度
ch1_p67_loss        packet loss, % of pings never answered / 封包遺失率
ch1_p70_throughput  bits per second sent to the player / 平均吞吐量
ch3_p90_estimated_rtt, ch3_p90_dev_rtt, ch3_p90_timeout  TimeoutInterval = EstimatedRTT + 4 * DevRTT (ms)

dproc  = time the server spends handling the player's message / server 處理訊息的時間
dqueue = time a message waits in the player's outbox / 訊息在送出佇列等待的時間
dtrans = L / R, message bits over the link rate / 訊息位元數除以鏈路速率
dprop  = RTT / 2 measured with ping and pong / 用 ping 與 pong 量到的 RTT 一半
"""

import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

# Link rate R in Mbps, used for dtrans = L / R and La/R / 鏈路速率 R（Mbps），用來算 dtrans 與 La/R
LINK_RATE_MBPS = 100
BITS_PER_BYTE = 8
BITS_PER_MEGABIT = 1_000_000
MS_PER_SECOND = 1000
SMOOTHING = 0.3
DIGITS = 3
PARTS = ("dproc", "dqueue", "dtrans", "dprop")
KEYS = {"dproc": "ch1_p55_dproc", "dqueue": "ch1_p55_dqueue", "dtrans": "ch1_p56_dtrans", "dprop": "ch1_p56_dprop"}
TOTAL_KEY = "ch1_p56_dtotal"
RTT_KEYS = ("ch3_p90_estimated_rtt", "ch3_p90_dev_rtt", "ch3_p90_timeout")
# EstimatedRTT = (1 - ALPHA) * EstimatedRTT + ALPHA * SampleRTT / DevRTT 的 BETA / ch3 p89-90
ALPHA, BETA, DEV_FACTOR = 0.125, 0.25, 4
THROUGHPUT_WINDOW = 10.0
BITS_PER_KILOBIT = 1000


@dataclass
class Delay:
    dproc: float = 0.0
    dqueue: float = 0.0
    dtrans: float = 0.0
    dprop: float = 0.0

    # Round every part first so the printed sum always adds up.
    # 先把每一項四捨五入，這樣印出來的加總一定對得上。
    def rounded(self) -> dict:
        parts = {KEYS[name]: round(getattr(self, name), DIGITS) for name in PARTS}
        return parts | {TOTAL_KEY: round(sum(parts.values()), DIGITS)}

    # show: variable names switched on in ICN_config.json, None means all / ICN_config.json 開啟的變數，None 代表全部
    # 滑鼠移上去浮出的第一行：每一項的算式 沒開的變數不寫
    def formula(self, show: set[str] | None = None) -> str:
        parts = self.rounded()
        terms = [f"{name} {parts[KEYS[name]]:.{DIGITS}f}" for name in PARTS if show is None or KEYS[name] in show]
        total = show is None or TOTAL_KEY in show
        if not terms and not total:
            return ""
        text = " + ".join(terms)
        if total:
            text = f"{TOTAL_KEY} = {text} = {parts[TOTAL_KEY]:.{DIGITS}f}" if terms else f"{TOTAL_KEY} = {parts[TOTAL_KEY]:.{DIGITS}f}"
        return f"{text} ms"


# Exponential smoothing so the numbers on the monitor do not jump around.
# 指數平滑，讓監控上的數字不會亂跳。
def smooth(old: float | None, sample: float) -> float:
    return sample if old is None else old + SMOOTHING * (sample - old)


# 1500 bps -> "1.5 kbps"
def rate_text(bps: float) -> str:
    return f"{bps / BITS_PER_KILOBIT:.2f} kbps" if bps >= BITS_PER_KILOBIT else f"{bps:.0f} bps"


def transmission_ms(size_bytes: int, rate_mbps: float) -> float:
    return size_bytes * BITS_PER_BYTE / (rate_mbps * BITS_PER_MEGABIT) * MS_PER_SECOND


class DelayBoard:
    def __init__(self, rate_mbps: float = LINK_RATE_MBPS, clock: Callable[[], float] = time.perf_counter) -> None:
        self.rate_mbps = rate_mbps
        self.clock = clock
        self.delays: dict[str, Delay] = {}
        self.seen: dict[str, set[str]] = {}
        self.pings: dict[str, tuple[int, float]] = {}
        self.counter = 0
        self.rtt: dict[str, tuple[float, float]] = {}
        self.pings_sent: dict[str, int] = {}
        self.pings_lost: dict[str, int] = {}
        self.sent_bits: dict[str, deque[tuple[float, int]]] = {}
        self.lock = threading.Lock()

    def _record(self, digest: str, part: str, sample: float) -> None:
        with self.lock:
            delay = self.delays.setdefault(digest, Delay())
            seen = self.seen.setdefault(digest, set())
            setattr(delay, part, smooth(getattr(delay, part) if part in seen else None, sample))
            seen.add(part)

    def record_proc(self, digest: str, seconds: float) -> None:
        self._record(digest, "dproc", seconds * MS_PER_SECOND)

    def record_sent(self, digest: str, waited_seconds: float, size_bytes: int) -> None:
        with self.lock:
            self.sent_bits.setdefault(digest, deque()).append((self.clock(), size_bytes * BITS_PER_BYTE))
        self._record(digest, "dqueue", waited_seconds * MS_PER_SECOND)
        self._record(digest, "dtrans", transmission_ms(size_bytes, self.rate_mbps))

    # Remember when a ping left so the pong can turn into an RTT.
    # 記下 ping 送出的時間，pong 回來時才算得出 RTT。
    def ping_sent(self, digest: str) -> int:
        with self.lock:
            self.counter += 1
            self.pings_sent[digest] = self.pings_sent.get(digest, 0) + 1
            if digest in self.pings:
                self.pings_lost[digest] = self.pings_lost.get(digest, 0) + 1
            self.pings[digest] = (self.counter, self.clock())
            return self.counter

    def pong(self, digest: str, number: int) -> bool:
        with self.lock:
            sent = self.pings.get(digest)
            if sent is None or sent[0] != number:
                return False
            del self.pings[digest]
            rtt = (self.clock() - sent[1]) * MS_PER_SECOND
            self.rtt[digest] = self._next_rtt(self.rtt.get(digest), rtt)
        self._record(digest, "dprop", rtt / 2)
        return True

    # ch3 p89-90: EstimatedRTT 與 DevRTT 的 EWMA 第一筆用 RFC 6298 的起始值 DevRTT = SampleRTT / 2
    @staticmethod
    def _next_rtt(old: tuple[float, float] | None, sample: float) -> tuple[float, float]:
        if old is None:
            return sample, sample / 2
        estimated, dev = old
        return (1 - ALPHA) * estimated + ALPHA * sample, (1 - BETA) * dev + BETA * abs(sample - estimated)

    def forget(self, digest: str) -> None:
        with self.lock:
            self.delays.pop(digest, None)
            self.seen.pop(digest, None)
            self.pings.pop(digest, None)
            for table in (self.rtt, self.pings_sent, self.pings_lost, self.sent_bits):
                table.pop(digest, None)

    # 最近 THROUGHPUT_WINDOW 秒送出的位元數 除以秒數 就是 ch1 p70 的吞吐量
    def _throughput(self, digest: str) -> float:
        window = self.sent_bits.get(digest)
        if not window:
            return 0.0
        now = self.clock()
        while window and now - window[0][0] > THROUGHPUT_WINDOW:
            window.popleft()
        return sum(bits for _, bits in window) / THROUGHPUT_WINDOW

    # 平常只顯示 dtotal 一個數字 算式與其他變數都放在 tip 滑鼠移上去才顯示
    def view(self, digest: str, show: set[str] | None = None) -> dict | None:
        with self.lock:
            delay = self.delays.get(digest)
            if delay is None:
                return None
            values = delay.rounded() | self._extra(digest)
            kept = {key: value for key, value in values.items() if show is None or key in show}
            tip = "\n".join(line for line in (delay.formula(show), self._extra_text(digest, show)) if line)
            items = [{"key": TOTAL_KEY, "text": f"{values[TOTAL_KEY]:.{DIGITS}f} ms", "tip": tip}] \
                if show is None or TOTAL_KEY in show else []
            return kept | {"text": items[0]["text"] if items else "", "tip": tip, "items": items}

    def _extra(self, digest: str) -> dict:
        bps = self._throughput(digest)
        sent = self.pings_sent.get(digest, 0)
        estimated, dev = self.rtt.get(digest, (0.0, 0.0))
        return {
            "ch1_p60_intensity": round(bps / (self.rate_mbps * BITS_PER_MEGABIT), 6),
            "ch1_p67_loss": round(self.pings_lost.get(digest, 0) / sent * 100, 1) if sent else 0.0,
            "ch1_p70_throughput": round(bps),
            "ch3_p90_estimated_rtt": round(estimated, DIGITS),
            "ch3_p90_dev_rtt": round(dev, DIGITS),
            "ch3_p90_timeout": round(estimated + DEV_FACTOR * dev, DIGITS),
        }

    # tip 的第二行：流量強度、遺失率、吞吐量與 RTT 三個數字 三個 RTT 都開著時寫成算式
    def _extra_text(self, digest: str, show: set[str] | None = None) -> str:
        data = self._extra(digest)
        on = lambda key: show is None or key in show  # noqa: E731
        pieces = []
        if on("ch1_p60_intensity"):
            pieces.append(f"La/R {data['ch1_p60_intensity']:.6f}")
        if on("ch1_p67_loss"):
            pieces.append(f"loss {data['ch1_p67_loss']:.1f}%")
        if on("ch1_p70_throughput"):
            pieces.append(f"throughput {rate_text(data['ch1_p70_throughput'])}")
        estimated, dev, timeout = (data[key] for key in RTT_KEYS)
        if all(on(key) for key in RTT_KEYS):
            pieces.append(f"EstimatedRTT {estimated:.2f} + {DEV_FACTOR} * DevRTT {dev:.2f} = TimeoutInterval {timeout:.2f} ms")
        else:
            for key, label, value in zip(RTT_KEYS, ("EstimatedRTT", "DevRTT", "TimeoutInterval"), (estimated, dev, timeout)):
                if on(key):
                    pieces.append(f"{label} {value:.2f} ms")
        return "  ".join(pieces)
