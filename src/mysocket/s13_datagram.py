import ctypes

from .s00_constants import MAX_DATAGRAM_SIZE, NO_FLAGS, SOCKET, SOCKET_ERROR, SOL_SOCKET, SO_RCVTIMEO
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error
from .s04_sockaddr import SOCKADDR_IN, make_sockaddr, parse_sockaddr
from .s05_bind import socket_setsockopt_int

# ---- ctypes 的 參數 跟 回傳 ----
ws2.sendto.argtypes = [SOCKET, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(SOCKADDR_IN), ctypes.c_int]
ws2.sendto.restype = ctypes.c_int

ws2.recvfrom.argtypes = [SOCKET, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(SOCKADDR_IN), ctypes.POINTER(ctypes.c_int)]
ws2.recvfrom.restype = ctypes.c_int


# ---- 送一個資料報到指定地址 因為 UDP 沒有連線 每次都要說送去哪 ----
def socket_sendto(handle: int, data: bytes, ip: str, port: int) -> int:
    if len(data) > MAX_DATAGRAM_SIZE:
        raise OSError(f"datagram too large: {len(data)} bytes")
    addr = make_sockaddr(ip, port)
    buf = ctypes.create_string_buffer(data, len(data))
    sent = ws2.sendto(handle, buf, len(data), NO_FLAGS, ctypes.byref(addr), ctypes.sizeof(addr))
    if sent == SOCKET_ERROR:
        raise_wsa_error("sendto")
    return sent


# ---- 收一個資料報 連同對方地址 因為 server 要知道是誰送的 ----
def socket_recvfrom(handle: int, size: int = MAX_DATAGRAM_SIZE) -> tuple[bytes, tuple[str, int]]:
    buf = ctypes.create_string_buffer(size)
    addr = SOCKADDR_IN()
    addr_len = ctypes.c_int(ctypes.sizeof(addr))
    got = ws2.recvfrom(handle, buf, size, NO_FLAGS, ctypes.byref(addr), ctypes.byref(addr_len))
    if got == SOCKET_ERROR:
        raise_wsa_error("recvfrom")
    return buf.raw[:got], parse_sockaddr(addr)


# ---- 設定 recv 最多等幾 ms 因為 UDP server 不說話時 client 才不會永遠卡住 ----
def set_recv_timeout(handle: int, milliseconds: int) -> None:
    socket_setsockopt_int(handle, SOL_SOCKET, SO_RCVTIMEO, milliseconds)
