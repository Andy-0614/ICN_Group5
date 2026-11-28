import ctypes

from .s00_constants import SOCKET, SOCKET_ERROR
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error
from .s04_sockaddr import SOCKADDR_IN, make_sockaddr

# ---- ctypes 的 參數 跟 回傳 ----
ws2.connect.argtypes = [SOCKET, ctypes.POINTER(SOCKADDR_IN), ctypes.c_int]  # 地址用 SOCKADDR_IN 因為只用 IPv4
ws2.connect.restype = ctypes.c_int


# ---- 連到 server 因為 TCP 要先建立連線才能收送 ----
def socket_connect(handle: int, ip: str, port: int) -> None:
    addr = make_sockaddr(ip, port)
    if ws2.connect(handle, ctypes.byref(addr), ctypes.sizeof(addr)) == SOCKET_ERROR:
        raise_wsa_error("connect")
