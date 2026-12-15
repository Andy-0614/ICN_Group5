import json

PING_KIND = "ping"
PONG_COMMAND = "pong"
# Control kinds that are not game events: never logged, never shown to the player.
# 控制用訊息，不是遊戲事件：不寫進 log，也不顯示給玩家。
QUIET_KINDS = (PING_KIND,)
# Seconds between server pings (dprop = RTT / 2) / server 每隔幾秒 ping 一次量 RTT
PING_SECONDS = 2
# UDP has no connection: a peer silent this long is treated as gone / UDP 沒有連線，靜默這麼久就視為離線
UDP_IDLE_SECONDS = 10


def encode(kind: str, info: dict) -> str:
    return json.dumps({"kind": kind, **info}, ensure_ascii=False)


def decode(text: str) -> tuple[str, dict]:
    data = json.loads(text)
    kind = str(data.pop("kind"))
    return kind, data


def encode_pong(number: int) -> str:
    return f"{PONG_COMMAND} {number}"


# "pong 7" gives 7, anything else gives None.
# 「pong 7」回傳 7，其他回傳 None。
def parse_pong(text: str) -> int | None:
    head, _, number = text.strip().partition(" ")
    return int(number) if head == PONG_COMMAND and number.isdigit() else None
