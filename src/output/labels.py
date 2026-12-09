from game.client_state import ClientState
from interface.messages import ZH, render_kind


def header_labels(state: ClientState) -> dict[str, str]:
    return {
        "number": f"{state.number} 號玩家" if state.number else "— 號玩家",
        "server": state.server,
        "first": f"第一個猜對的玩家是 {state.first} 號" if state.first else "",
        "winners": f"猜對 {state.winners}/{state.total}",
        "lobby": f"已準備 {state.ready_count}/{state.connected_count} 人",
        "notice": render_kind(state.notice_kind, state.notice_info, ZH),
    }
