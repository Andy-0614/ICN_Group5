"""Network settings in ICN_config.json: ch3_p2_udp and one switch per ch{n}_p{m}_name variable.
網路相關設定，存在 ICN_config.json：ch3_p2_udp 與每個 ch{n}_p{m}_名稱 變數各一個開關。"""

import json
from pathlib import Path

from env.config_file import save_json

CONFIG = Path(__file__).resolve().parent.parent.parent / "ICN_config.json"
TCP, UDP = "TCP", "UDP"
MODES = (TCP, UDP)
# ch3_p2_udp: false = TCP, true = UDP (Chapter 3 p2) / false 是 TCP，true 是 UDP（第 3 章 p2）
# every other key is a course variable ch{n}_p{m}_name, true = show it on the monitor, see docs/course_reference.md
# 其他每個 key 都是課程變數 ch{n}_p{m}_名稱，true 代表顯示在監控頁，說明見 docs/course_reference.md
UDP_KEY = "ch3_p2_udp"
# Other network numbers are constants: LINK_RATE_MBPS in game/net_delay.py, PING_SECONDS and UDP_IDLE_SECONDS in interface/protocol.py.
# 其他網路數字是常數：LINK_RATE_MBPS 在 game/net_delay.py，PING_SECONDS 與 UDP_IDLE_SECONDS 在 interface/protocol.py。
VARIABLES = (
    "ch1_p55_dproc", "ch1_p55_dqueue", "ch1_p56_dtrans", "ch1_p56_dprop", "ch1_p56_dtotal",
    "ch1_p60_intensity", "ch1_p67_loss", "ch1_p70_throughput",
    "ch3_p90_estimated_rtt", "ch3_p90_dev_rtt", "ch3_p90_timeout",
)
DEFAULTS = {
    "mode": TCP,
    "display": dict.fromkeys(VARIABLES, True),
}


# Turn any text into TCP or UDP, None when it is neither.
# 把任意文字轉成 TCP 或 UDP，都不是就回傳 None。
def parse_mode(text: object) -> str | None:
    value = str(text).strip().upper()
    return value if value in MODES else None


# Read the file, fall back to defaults for missing or broken values. Returns the mode as "TCP" or "UDP".
# 讀檔，缺的或壞掉的值用預設。mode 以 "TCP" 或 "UDP" 回傳。
def load_net_config(file: Path = CONFIG) -> dict:
    data: dict = {}
    if file.exists():
        try:
            loaded = json.loads(file.read_text(encoding="utf-8"))
            data = loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            data = {}
    return {"mode": UDP if data.get(UDP_KEY) is True else TCP,
            "display": {key: bool(data.get(key, True)) for key in VARIABLES}}


# Write the whole file so every key is visible to the user.
# 整份寫回，讓使用者看得到每個欄位。
def save_net_config(changes: dict, file: Path = CONFIG) -> dict:
    data = load_net_config(file) | changes
    save_json({UDP_KEY: data["mode"] == UDP} | data["display"], file)
    return data


def remember_mode(mode: str) -> None:
    save_net_config({"mode": mode})


MODE_FLAG = "--mode"


# 取出 --mode tcp|udp 回傳 (剩下的參數, 協定)，沒寫回傳 None，值錯誤回傳 ""。
# Pull out --mode tcp|udp: (remaining args, mode), None when absent, "" when the value is bad.
def split_mode_arg(args: list[str]) -> tuple[list[str], str | None]:
    if MODE_FLAG not in args:
        return args, None
    index = args.index(MODE_FLAG)
    value = args[index + 1] if index + 1 < len(args) else ""
    return args[:index] + args[index + 2:], parse_mode(value) or ""
