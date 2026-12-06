import threading

from interface.types import Addr

_print_lock = threading.Lock()


def one_line(text: str) -> str:
    return text.replace("\n", " ")


def fmt_send(me_role: str, me: Addr, peer_role: str, peer: Addr, data: str) -> str:
    data = one_line(data)
    return f"[{me_role}] {me[0]}:{me[1]} send({data}) > [{peer_role}] {peer[0]}:{peer[1]} read({data})"


def fmt_recv(me_role: str, me: Addr, peer_role: str, peer: Addr, data: str) -> str:
    data = one_line(data)
    return f"[{me_role}] {me[0]}:{me[1]} read({data}) < [{peer_role}] {peer[0]}:{peer[1]} send({data})"


def show(text: str) -> None:
    with _print_lock:
        print(text)


def log_send(me_role: str, me: Addr, peer_role: str, peer: Addr, data: str) -> None:
    show(fmt_send(me_role, me, peer_role, peer, data))


def log_recv(me_role: str, me: Addr, peer_role: str, peer: Addr, data: str) -> None:
    show(fmt_recv(me_role, me, peer_role, peer, data))


def info(role: str, text: str) -> None:
    show(f"[{role}] {text}")
