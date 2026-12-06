import ctypes

from .s00_constants import AF_INET, SIN_ZERO_LEN
from .s03_byte_order import IPV4_BYTES, htons, inet_ntop, inet_pton, ntohs


# ---- in_addr 結構 = IPv4 的 4 bytes ----
class IN_ADDR(ctypes.Structure):
    _fields_ = [("s_b", IPV4_BYTES)]


# ---- sockaddr_in 結構 ----
class SOCKADDR_IN(ctypes.Structure):
    _fields_ = [
        ("sin_family", ctypes.c_ushort),                 # 地址種類 = AF_INET
        ("sin_port",   ctypes.c_ushort),                 # port 網路順序
        ("sin_addr",   IN_ADDR),                         # IP 網路順序
        ("sin_zero",   ctypes.c_char * SIN_ZERO_LEN),    # 補 0 湊滿 16 bytes
    ]


# ---- (ip, port) 轉成 SOCKADDR_IN 因為 bind 跟 connect 要用 ----
def make_sockaddr(ip: str, port: int) -> SOCKADDR_IN:
    addr = SOCKADDR_IN()  # sin_zero 不用填 因為 ctypes 新建的 struct 全部是 0
    addr.sin_family = AF_INET
    addr.sin_port = htons(port)
    addr.sin_addr.s_b = inet_pton(ip)
    return addr


# ---- SOCKADDR_IN 轉回 (ip, port) 因為 accept 拿到的是 SOCKADDR_IN ----
def parse_sockaddr(addr: SOCKADDR_IN) -> tuple[str, int]:
    return inet_ntop(addr.sin_addr.s_b), ntohs(addr.sin_port)
