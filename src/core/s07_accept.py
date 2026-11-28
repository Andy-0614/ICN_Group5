import ctypes

from .s00_constants import INVALID_SOCKET, SOCKET
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error
from .s04_sockaddr import SOCKADDR_IN, parse_sockaddr

# ---- ctypes 的 參數 跟 回傳 ----
ws2.accept.argtypes = [SOCKET, ctypes.POINTER(SOCKADDR_IN), ctypes.POINTER(ctypes.c_int)]  # 長度用指標 因為系統會寫回實際長度
ws2.accept.restype = SOCKET


# ---- 接一個 client 回傳新的 handle 因為原本的要繼續 listen ----
def socket_accept(handle: int) -> tuple[int, tuple[str, int]]:
    addr = SOCKADDR_IN()                          # 系統會把 client 地址寫進來
    addr_len = ctypes.c_int(ctypes.sizeof(addr))  # 告訴系統 addr 有多大
    client = ws2.accept(handle, ctypes.byref(addr), ctypes.byref(addr_len))
    if client == INVALID_SOCKET:
        raise_wsa_error("accept")
    return client, parse_sockaddr(addr)
