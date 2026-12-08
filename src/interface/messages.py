from interface.types import Event

EN, ZH = "en", "zh"

TEXT = {
    "welcome":     "connected\npress j to enter the next round",
    "lobby":       "entered {entered}/{connected}  ready {ready}/{entered}",
    "entered":     "you entered the game\npress s when you are ready",
    "ready":       "you are ready\nthe round starts when everyone who entered is ready\npress s again to cancel",
    "unready":     "ready cancelled",
    "not_entered": "enter the game first (j)\nthen press s when you are ready",
    "forfeit":     "you left this round\nenter the next round after it ends",
    "not_playing": "you are not playing this round",
    "bye":         "you left",
    "connecting":  "connecting {target}",
    "bad_target":  "target should look like\n127.0.0.1:2026 or https://xxx.ngrok-free.app",
    "connect_error": "cannot connect to {target}",
    "disconnected": "lost connection to server",
    "duplicate":   "connected twice within 1 second\nplease try again",
    "busy":         "a round is running\nwait until everyone finishes or leaves",
    "start":       "game start! you are player {number}\n{total} players, guess {length} unique digits",
    "not_started": "the round has not started",
    "not_joined":  "you are not in this round\nwait for the next one",
    "already_won": "you already got it\nwait for the others",
    "result":      "{guess} {result}",
    "too_fast":    "too fast\nwait {wait} s before guessing again",
    "win":         "you got it!",
    "someone_won": "player {number} got it!\n{winners}/{total} done, the rest can keep guessing",
    "round_end":   "round over, {winners}/{total} got it, answer {ans}\npress j to enter the next round",
}


def render_kind(kind: str, info: dict, lang: str = EN) -> str:
    if lang == ZH:
        from interface.i18n_zh import translate
        return translate(kind, info)
    return fill(TEXT.get(kind), kind, info)


def fill(template: str | None, kind: str, info: dict) -> str:
    if template is None:
        return kind
    try:
        return template.format(**info)
    except (KeyError, IndexError):
        return template


def render(event: Event) -> str:
    return render_kind(event.kind, event.info)
