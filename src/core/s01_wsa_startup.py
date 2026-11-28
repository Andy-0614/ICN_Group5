import ctypes
from ctypes import wintypes

from .s00_constants import (
    NULL_TERMINATOR,
    SUCCESS,
    WINSOCK_VERSION,
    WSADESCRIPTION_LEN,
    WSASYS_STATUS_LEN,
)

# ---- 使用更底層的 ws2_32 來實作 socket 用 WinDLL 因為 Win32 API 是 stdcall ----
ws2 = ctypes.WinDLL("ws2_32")


# ---- WSADATA 結構 ----
class WSADATA(ctypes.Structure):
    _fields_ = [
        ("wVersion",       wintypes.WORD),     # 實際拿到的版本
        ("wHighVersion",   wintypes.WORD),     # 系統支援的最高版本
        ("iMaxSockets",    ctypes.c_ushort),   # 舊欄位 已不使用
        ("iMaxUdpDg",      ctypes.c_ushort),   # 舊欄位 已不使用
        ("lpVendorInfo",   ctypes.c_char_p),   # 舊欄位 已不使用
        ("szDescription",  ctypes.c_char * (WSADESCRIPTION_LEN + NULL_TERMINATOR)),  # Winsock 說明文字
        ("szSystemStatus", ctypes.c_char * (WSASYS_STATUS_LEN + NULL_TERMINATOR)),   # Winsock 狀態文字
    ]


# ---- ctypes 的 參數 跟 回傳 因為 ctypes 讀不到 C 的型別 ----
ws2.WSAStartup.argtypes = [wintypes.WORD, ctypes.POINTER(WSADATA)]
ws2.WSAStartup.restype = ctypes.c_int

ws2.WSACleanup.argtypes = []
ws2.WSACleanup.restype = ctypes.c_int

ws2.WSAGetLastError.argtypes = []
ws2.WSAGetLastError.restype = ctypes.c_int


# ---- 取得錯誤碼 因為 Winsock 失敗只回覆 -1 ----
def wsa_last_error() -> int:
    return ws2.WSAGetLastError()


# ---- 啟動 Winsock 因為 Windows 規定先講好版本才能用 socket ----
def wsa_startup() -> WSADATA:
    data = WSADATA()
    ret = ws2.WSAStartup(WINSOCK_VERSION, ctypes.byref(data))
    if ret != SUCCESS:  # WSAStartup 的錯誤碼直接在回傳值
        raise OSError(ret, f"WSAStartup failed: {ret}")
    return data


# ---- 關閉 Winsock 因為跟 wsa_startup 是一對 ----
def wsa_cleanup() -> None:
    if ws2.WSACleanup() != SUCCESS:
        err = wsa_last_error()
        raise OSError(err, f"WSACleanup failed: {err}")
