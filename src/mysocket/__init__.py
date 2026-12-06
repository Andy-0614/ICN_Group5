# ---- 用 ctypes 呼叫 ws2_32.dll 實作 socket 因為作業禁用 Python 的 socket module ----
from .s10_my_socket import MySocket, winsock

__all__ = ["MySocket", "winsock"]
