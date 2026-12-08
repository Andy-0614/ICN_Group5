from game.client_state import ClientState
from game.time_limit import clock_text
from interface.messages import ZH, render_kind


def player_title(state: ClientState) -> str:
    if state.name:
        return f"{state.name} · {state.number} 號" if state.number else state.name
    return f"{state.number} 號玩家" if state.number else "— 號玩家"


# 有時間限制的局才顯示倒數
def timer_label(state: ClientState) -> str:
    return f"剩 {clock_text(state.remaining)}" if state.ends_at and state.on else ""


def header_labels(state: ClientState) -> dict[str, str]:
    return {
        "number": player_title(state),
        "server": state.server,
        "first": f"第一個猜對 {state.first_name or f'{state.first} 號'}" if state.first else "",
        "winners": f"猜對 {state.winners}/{state.total}",
        "timer": timer_label(state),
        "lobby": "遊戲進行中" if state.on else
                 f"已進入 {state.entered_count}/{state.connected_count} 人  已準備 {state.ready_count}/{state.entered_count} 人",
        "notice": render_kind(state.notice_kind, state.notice_info, ZH),
    }
