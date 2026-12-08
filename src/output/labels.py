from game.client_state import ClientState
from game.time_limit import clock_text
from interface.messages import ZH, render_kind
from interface.ui_text import ui


def player_title(state: ClientState, lang: str = ZH) -> str:
    if state.name:
        return ui("player_named_number", lang, name=state.name, number=state.number) if state.number else state.name
    return ui("player_number", lang, number=state.number) if state.number else ui("player_none", lang)


# 有時間限制的局才顯示倒數
def timer_label(state: ClientState, lang: str = ZH) -> str:
    return ui("timer", lang, clock=clock_text(state.remaining)) if state.ends_at and state.on else ""


def first_label(state: ClientState, lang: str = ZH) -> str:
    if not state.first:
        return ""
    return ui("first_winner", lang, who=state.first_name or ui("number_short", lang, number=state.first))


def lobby_label(state: ClientState, lang: str = ZH) -> str:
    if state.on:
        return ui("round_on", lang)
    return ui("lobby_count", lang, entered=state.entered_count, connected=state.connected_count,
              ready=state.ready_count)


def header_labels(state: ClientState, lang: str = ZH) -> dict[str, str]:
    return {
        "number": player_title(state, lang),
        "server": state.server,
        "first": first_label(state, lang),
        "winners": ui("winners", lang, winners=state.winners, total=state.total),
        "timer": timer_label(state, lang),
        "lobby": lobby_label(state, lang),
        "notice": render_kind(state.notice_kind, state.notice_info, lang),
    }
