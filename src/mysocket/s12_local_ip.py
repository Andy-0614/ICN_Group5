import ctypes

from .s00_constants import AF_INET, INADDR_LOOPBACK, SOCKET, SOCKET_ERROR
from .s01_wsa_startup import ws2
from .s02_socket_handle import raise_wsa_error, socket_close, socket_create
from .s04_sockaddr import SOCKADDR_IN, parse_sockaddr
from .s08_connect import socket_connect

SOCK_DGRAM = 2
IPPROTO_UDP = 17
ROUTE_PROBE = ("8.8.8.8", 53)

ws2.getsockname.argtypes = [SOCKET, ctypes.POINTER(SOCKADDR_IN), ctypes.POINTER(ctypes.c_int)]
ws2.getsockname.restype = ctypes.c_int


def socket_local_addr(handle: int) -> tuple[str, int]:
    addr = SOCKADDR_IN()
    addr_len = ctypes.c_int(ctypes.sizeof(addr))
    if ws2.getsockname(handle, ctypes.byref(addr), ctypes.byref(addr_len)) == SOCKET_ERROR:
        raise_wsa_error("getsockname")
    return parse_sockaddr(addr)


def local_ipv4() -> str:
    handle = socket_create(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
    try:
        socket_connect(handle, *ROUTE_PROBE)
        return socket_local_addr(handle)[0]
    except OSError:
        return INADDR_LOOPBACK
    finally:
        socket_close(handle)
