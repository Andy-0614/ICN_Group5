import ctypes

from .s00_constants import SOCKET, SOCKET_ERROR, SOMAXCONN
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error

# ---- ctypes 的 參數 跟 回傳 ----
ws2.listen.argtypes = [SOCKET, ctypes.c_int]
ws2.listen.restype = ctypes.c_int


# ---- 開始接受連線 因為 bind 只佔住 port 要 listen 系統才收連線 ----
def socket_listen(handle: int, backlog: int = SOMAXCONN) -> None:
    if ws2.listen(handle, backlog) == SOCKET_ERROR:
        raise_wsa_error("listen")
