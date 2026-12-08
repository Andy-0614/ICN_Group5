from game.client_state import ClientState
from interface.messages import ZH, render_kind


def header_labels(state: ClientState) -> dict[str, str]:
    return {
        "number": f"{state.number} 號玩家" if state.number else "— 號玩家",
        "server": state.server,
        "first": f"第一個猜對 {state.first} 號" if state.first else "",
        "winners": f"猜對 {state.winners}/{state.total}",
        "lobby": "遊戲進行中" if state.on else
                 f"已進入 {state.entered_count}/{state.connected_count} 人  已準備 {state.ready_count}/{state.entered_count} 人",
        "notice": render_kind(state.notice_kind, state.notice_info, ZH),
    }
