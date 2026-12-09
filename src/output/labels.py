from game.client_state import ClientState
from interface.messages import render_kind
from interface.ui_text import DEFAULT_LANG, pick_lang, ui


def header_labels(state: ClientState, lang: str = DEFAULT_LANG) -> dict[str, str]:
    lang = pick_lang(lang)
    return {
        "number": ui("number", lang, number=state.number) if state.number else ui("number_none", lang),
        "server": state.server,
        "first": ui("first", lang, first=state.first) if state.first else "",
        "winners": ui("winners", lang, winners=state.winners, total=state.total),
        "lobby": ui("lobby", lang, ready=state.ready_count, connected=state.connected_count),
        "notice": render_kind(state.notice_kind, state.notice_info, lang),
    }
