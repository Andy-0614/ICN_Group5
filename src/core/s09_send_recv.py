import ctypes

from .s00_constants import (
    LENGTH_PREFIX_SIZE,
    MAX_MESSAGE_SIZE,
    MESSAGE_ENCODING,
    NETWORK_BYTE_ORDER,
    NO_FLAGS,
    RECV_BUFFER_SIZE,
    RECV_CLOSED,
    SOCKET,
    SOCKET_ERROR,
)
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error

# ---- ctypes 的 參數 跟 回傳 buffer 用 c_void_p 因為傳的是 C 的記憶體 ----
ws2.send.argtypes = [SOCKET, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
ws2.send.restype = ctypes.c_int

ws2.recv.argtypes = [SOCKET, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
ws2.recv.restype = ctypes.c_int


# ---- 送一次 回傳實際送出的 bytes 數 ----
def socket_send(handle: int, data: bytes) -> int:
    buf = ctypes.create_string_buffer(data, len(data))  # 複製到 C 的記憶體 因為 send 要 char 指標
    sent = ws2.send(handle, buf, len(data), NO_FLAGS)
    if sent == SOCKET_ERROR:
        raise_wsa_error("send")
    return sent


# ---- 收一次 最多 size bytes ----
def socket_recv(handle: int, size: int = RECV_BUFFER_SIZE) -> bytes:
    buf = ctypes.create_string_buffer(size)  # 準備空間 因為 recv 會寫進來
    got = ws2.recv(handle, buf, size, NO_FLAGS)
    if got == SOCKET_ERROR:
        raise_wsa_error("recv")
    return buf.raw[:got]  # 只取 got 個 因為 got 才是實際收到的長度


# ---- 送到全部送完 因為 send 一次不保證送完 ----
def send_all(handle: int, data: bytes) -> None:
    view = memoryview(data)  # 用 memoryview 因為切片不會複製資料
    while view:
        sent = socket_send(handle, bytes(view))
        view = view[sent:]


# ---- 收到剛好 size bytes 因為 recv 一次不保證收滿 ----
def recv_exact(handle: int, size: int) -> bytes:
    chunks = []
    remaining = size
    while remaining:
        chunk = socket_recv(handle, min(remaining, RECV_BUFFER_SIZE))
        if len(chunk) == RECV_CLOSED:
            raise ConnectionError(f"connection closed, still need {remaining} bytes")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


# ---- 送一則訊息 前面加 4 bytes 長度 因為 TCP 沒有訊息邊界 ----
def send_message(handle: int, text: str) -> None:
    body = text.encode(MESSAGE_ENCODING)
    if len(body) > MAX_MESSAGE_SIZE:
        raise ValueError(f"message too large: {len(body)} bytes")
    header = len(body).to_bytes(LENGTH_PREFIX_SIZE, NETWORK_BYTE_ORDER)
    send_all(handle, header + body)


# ---- 收一則訊息 先收長度再收內容 因為要知道這則有多長 ----
def recv_message(handle: int) -> str:
    header = recv_exact(handle, LENGTH_PREFIX_SIZE)
    length = int.from_bytes(header, NETWORK_BYTE_ORDER)
    if length > MAX_MESSAGE_SIZE:
        raise ValueError(f"message too large: {length} bytes")
    return recv_exact(handle, length).decode(MESSAGE_ENCODING)
