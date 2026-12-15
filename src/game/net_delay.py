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
# (畫在面板上的數字, 它的浮動說明包含哪些變數) / (shown on the panel, variables listed in its hover text)
CHIPS = (
    (TOTAL_KEY, (TOTAL_KEY, "ch1_p55_dproc", "ch1_p55_dqueue", "ch1_p56_dtrans", "ch1_p56_dprop",
                 "ch3_p90_estimated_rtt", "ch3_p90_dev_rtt", "ch3_p90_timeout")),
    ("ch1_p67_loss", ("ch1_p67_loss", "ch1_p60_intensity", "ch1_p70_throughput")),
)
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

    # 每個開啟的變數一項：text 是畫在面板上的數字 tip 是滑鼠移上去浮出的「變數名稱 = 值」
    def view(self, digest: str, show: set[str] | None = None) -> dict | None:
        with self.lock:
            delay = self.delays.get(digest)
            if delay is None:
                return None
            values = delay.rounded() | self._extra(digest)
            kept = {key: value for key, value in values.items() if show is None or key in show}
            return kept | {"items": self._chips(self._items(values), show)}

    # 面板上只畫對使用者有意義的兩個數字 延遲與掉封包 其餘都放在這三個的浮動說明裡 一個數字一行「變數名稱 = 值」
    @staticmethod
    def _chips(rows: list[dict], show: set[str] | None) -> list[dict]:
        by_key = {row["key"]: row for row in rows}
        on = lambda key: show is None or key in show  # noqa: E731
        chips = []
        for head, group in CHIPS:
            if on(head):
                tip = "\n".join(by_key[key]["tip"] for key in group if on(key))
                chips.append({"key": head, "text": by_key[head]["text"], "tip": tip, "strong": head == TOTAL_KEY, "gap": True})
        return chips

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

    # gap 代表這一項後面多空一點 把第 1 章延遲、流量、第 3 章 RTT 分成三群 strong 是總結 dtotal
    @staticmethod
    def _items(v: dict) -> list[dict]:
        ms, rtt = (lambda key: f"{v[key]:.{DIGITS}f}"), (lambda key: f"{v[key]:.2f}")
        short = lambda key: f"{v[key]:.2f}"  # noqa: E731  畫在面板上的數字不用那麼精確 完整數字在 tip
        total = f"{TOTAL_KEY} = dproc + dqueue + dtrans + dprop = " + " + ".join(ms(KEYS[name]) for name in PARTS)
        timeout = ("ch3_p90_timeout = EstimatedRTT + 4 * DevRTT = "
                   f"{rtt('ch3_p90_estimated_rtt')} + 4 * {rtt('ch3_p90_dev_rtt')}")
        rows = (
            ("ch1_p55_dproc", short("ch1_p55_dproc"), f"ch1_p55_dproc = {ms('ch1_p55_dproc')} ms"),
            ("ch1_p55_dqueue", short("ch1_p55_dqueue"), f"ch1_p55_dqueue = {ms('ch1_p55_dqueue')} ms"),
            ("ch1_p56_dtrans", short("ch1_p56_dtrans"), f"ch1_p56_dtrans = L / R = {ms('ch1_p56_dtrans')} ms"),
            ("ch1_p56_dprop", short("ch1_p56_dprop"), f"ch1_p56_dprop = RTT / 2 = {ms('ch1_p56_dprop')} ms"),
            (TOTAL_KEY, f"{short(TOTAL_KEY)} ms", f"{total} = {ms(TOTAL_KEY)} ms"),
            ("ch1_p60_intensity", f"{v['ch1_p60_intensity']:.3f}", f"ch1_p60_intensity = La / R = {v['ch1_p60_intensity']:.6f}"),
            ("ch1_p67_loss", f"{v['ch1_p67_loss']:.1f}%", f"ch1_p67_loss = {v['ch1_p67_loss']:.1f} %"),
            ("ch1_p70_throughput", rate_text(v["ch1_p70_throughput"]), f"ch1_p70_throughput = {rate_text(v['ch1_p70_throughput'])}"),
            ("ch3_p90_estimated_rtt", rtt("ch3_p90_estimated_rtt"), f"ch3_p90_estimated_rtt = EstimatedRTT = {rtt('ch3_p90_estimated_rtt')} ms"),
            ("ch3_p90_dev_rtt", rtt("ch3_p90_dev_rtt"), f"ch3_p90_dev_rtt = DevRTT = {rtt('ch3_p90_dev_rtt')} ms"),
            ("ch3_p90_timeout", rtt("ch3_p90_timeout"), f"{timeout} = {rtt('ch3_p90_timeout')} ms"),
        )
        gaps = {TOTAL_KEY, "ch1_p70_throughput"}
        return [{"key": key, "text": text, "tip": tip, "strong": key == TOTAL_KEY, "gap": key in gaps}
                for key, text, tip in rows]
