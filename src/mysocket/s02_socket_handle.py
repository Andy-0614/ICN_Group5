import ctypes

from .s00_constants import (
    AF_INET,
    INVALID_SOCKET,
    IPPROTO_TCP,
    SOCK_STREAM,
    SOCKET,
    SOCKET_ERROR,
    SD_BOTH,
)
from .s01_wsa_startup import ws2, wsa_last_error

# ---- ctypes 的 參數 跟 回傳 ----
ws2.socket.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
ws2.socket.restype = SOCKET  # 回傳型別 = SOCKET 因為 handle 是 8 bytes

ws2.closesocket.argtypes = [SOCKET]
ws2.closesocket.restype = ctypes.c_int

ws2.shutdown.argtypes = [SOCKET, ctypes.c_int]
ws2.shutdown.restype = ctypes.c_int


# ---- 取錯誤碼並丟出 OSError 因為每個 function 的錯誤處理都一樣 ----
def raise_wsa_error(func_name: str) -> None:
    err = wsa_last_error()
    raise OSError(err, f"{func_name} failed: {err}")


# ---- 建立 socket 回傳 handle 預設 IPv4 + TCP 因為遊戲要可靠的連線 ----
def socket_create(
    family: int = AF_INET,
    sock_type: int = SOCK_STREAM,
    protocol: int = IPPROTO_TCP,
) -> int:
    handle = ws2.socket(family, sock_type, protocol)
    if handle == INVALID_SOCKET:
        raise_wsa_error("socket")
    return handle


# ---- 停止收送 因為別的 thread 卡在 recv 時 這樣它會收到 0 然後自己結束 ----
def socket_shutdown(handle: int, how: int = SD_BOTH) -> None:
    if ws2.shutdown(handle, how) == SOCKET_ERROR:
        raise_wsa_error("shutdown")


# ---- 關閉 socket 因為跟 socket_create 是一對 ----
def socket_close(handle: int) -> None:
    if ws2.closesocket(handle) == SOCKET_ERROR:
        raise_wsa_error("closesocket")
