import ctypes

from .s00_constants import OPTION_ON, SO_EXCLUSIVEADDRUSE, SOCKET, SOCKET_ERROR, SOL_SOCKET
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error
from .s04_sockaddr import SOCKADDR_IN, make_sockaddr

# ---- ctypes 的 參數 跟 回傳 ----
ws2.setsockopt.argtypes = [SOCKET, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]  # 設定值用 c_void_p 因為可以是任何型別
ws2.setsockopt.restype = ctypes.c_int

ws2.bind.argtypes = [SOCKET, ctypes.POINTER(SOCKADDR_IN), ctypes.c_int]  # 地址用 SOCKADDR_IN 因為只用 IPv4
ws2.bind.restype = ctypes.c_int


# ---- 改整數型別的 socket 設定 包成 c_int 傳指標 因為 setsockopt 要記憶體位置 ----
def socket_setsockopt_int(handle: int, level: int, option: int, value: int) -> None:
    optval = ctypes.c_int(value)
    ret = ws2.setsockopt(handle, level, option, ctypes.byref(optval), ctypes.sizeof(optval))
    if ret == SOCKET_ERROR:
        raise_wsa_error("setsockopt")


# ---- 設定 port 獨佔 因為微軟建議 Windows server 這樣做 ----
def set_exclusive_addr_use(handle: int) -> None:
    socket_setsockopt_int(handle, SOL_SOCKET, SO_EXCLUSIVEADDRUSE, OPTION_ON)


# ---- 綁定 ip:port 因為 server 要固定地址讓 client 連 ----
def socket_bind(handle: int, ip: str, port: int) -> None:
    addr = make_sockaddr(ip, port)
    if ws2.bind(handle, ctypes.byref(addr), ctypes.sizeof(addr)) == SOCKET_ERROR:
        raise_wsa_error("bind")
