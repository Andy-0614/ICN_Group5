import ctypes

from .s00_constants import (
    AF_INET,
    INET_ADDRSTRLEN,
    INET_PTON_INVALID,
    INET_PTON_SUCCESS,
    IPV4_ADDR_LEN,
    PORT_MAX,
    PORT_MIN,
    TEXT_ENCODING,
)
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error

# ---- IPv4 地址 = 4 個無號 byte 因為每段是 0~255 ----
IPV4_BYTES = ctypes.c_ubyte * IPV4_ADDR_LEN

# ---- ctypes 的 參數 跟 回傳 ----
ws2.htons.argtypes = [ctypes.c_ushort]
ws2.htons.restype = ctypes.c_ushort

ws2.ntohs.argtypes = [ctypes.c_ushort]
ws2.ntohs.restype = ctypes.c_ushort

ws2.inet_pton.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p]
ws2.inet_pton.restype = ctypes.c_int

ws2.inet_ntop.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t]
ws2.inet_ntop.restype = ctypes.c_char_p


# ---- 檢查 port 範圍 因為 ctypes 轉 c_ushort 不會檢查 ----
def check_port(port: int) -> None:
    if not PORT_MIN <= port <= PORT_MAX:
        raise ValueError(f"port must be {PORT_MIN}..{PORT_MAX}, got {port}")


# ---- port 轉成網路順序 因為電腦是 little-endian 網路是 big-endian ----
def htons(port: int) -> int:
    check_port(port)
    return ws2.htons(port)


# ---- port 轉回電腦順序 ----
def ntohs(port: int) -> int:
    return ws2.ntohs(port)


# ---- IP 文字轉成 4 bytes 因為系統只吃 bytes ----
def inet_pton(ip: str) -> "ctypes.Array[ctypes.c_ubyte]":
    buf = IPV4_BYTES()
    ret = ws2.inet_pton(AF_INET, ip.encode(TEXT_ENCODING), ctypes.byref(buf))
    if ret == INET_PTON_INVALID:  # 格式錯跟系統錯分開報 因為格式錯是呼叫的人的問題
        raise ValueError(f"invalid IPv4 address: {ip!r}")
    if ret != INET_PTON_SUCCESS:
        raise_wsa_error("inet_pton")
    return buf


# ---- 4 bytes 轉回 IP 文字 因為要顯示給人看 ----
def inet_ntop(addr: "ctypes.Array[ctypes.c_ubyte]") -> str:
    out = ctypes.create_string_buffer(INET_ADDRSTRLEN)
    ret = ws2.inet_ntop(AF_INET, ctypes.byref(addr), out, INET_ADDRSTRLEN)
    if ret is None:  # 失敗的時候 回覆 NULL = None
        raise_wsa_error("inet_ntop")
    return out.value.decode(TEXT_ENCODING)
