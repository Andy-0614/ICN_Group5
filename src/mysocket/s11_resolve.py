import ctypes

from .s00_constants import AF_INET, IPPROTO_TCP, SOCK_STREAM, SUCCESS
from .s01_wsa_startup import ws2
from .s03_byte_order import inet_ntop, inet_pton
from .s04_sockaddr import SOCKADDR_IN


class ADDRINFOA(ctypes.Structure):
    pass


ADDRINFOA._fields_ = [
    ("ai_flags", ctypes.c_int),
    ("ai_family", ctypes.c_int),
    ("ai_socktype", ctypes.c_int),
    ("ai_protocol", ctypes.c_int),
    ("ai_addrlen", ctypes.c_size_t),
    ("ai_canonname", ctypes.c_char_p),
    ("ai_addr", ctypes.POINTER(SOCKADDR_IN)),
    ("ai_next", ctypes.POINTER(ADDRINFOA)),
]

ws2.getaddrinfo.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(ADDRINFOA),
                            ctypes.POINTER(ctypes.POINTER(ADDRINFOA))]
ws2.getaddrinfo.restype = ctypes.c_int
ws2.freeaddrinfo.argtypes = [ctypes.POINTER(ADDRINFOA)]
ws2.freeaddrinfo.restype = None


def is_ipv4(host: str) -> bool:
    try:
        inet_pton(host)
    except (OSError, ValueError):
        return False
    return True


def resolve_ipv4(host: str) -> str:
    if is_ipv4(host):
        return host
    hints = ADDRINFOA(ai_family=AF_INET, ai_socktype=SOCK_STREAM, ai_protocol=IPPROTO_TCP)
    result = ctypes.POINTER(ADDRINFOA)()
    code = ws2.getaddrinfo(host.encode("idna"), None, ctypes.byref(hints), ctypes.byref(result))
    if code != SUCCESS:
        raise OSError(code, f"getaddrinfo failed: {code}")
    try:
        return inet_ntop(result.contents.ai_addr.contents.sin_addr.s_b)
    finally:
        ws2.freeaddrinfo(result)
