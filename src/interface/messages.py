from game.names import player_label
from interface.types import Event

EN, ZH = "en", "zh"

TEXT = {
    "welcome":     "connected\npress Enter (j) to start",
    "lobby":       "entered {entered}/{connected}  ready {ready}/{entered}",
    "entered":     "you entered the game\npress Ready? (s) when you are ready",
    "ready":       "you are ready\nthe round starts when everyone who entered is ready\npress it again (s) to cancel",
    "unready":     "ready cancelled",
    "not_entered": "press Enter (j) first\nthen Ready? (s) when you are ready",
    "forfeit":     "you left this round\npress Join round (j) to come back",
    "not_playing": "you are not playing this round",
    "cannot_watch": "finish your own guesses first",
    "bye":         "you left",
    "connecting":  "connecting {target}",
    "bad_target":  "target should look like\n127.0.0.1:2026 or https://xxx.ngrok-free.app",
    "connect_error": "cannot connect to {target}",
    "disconnected": "lost connection to server",
    "reconnecting": "connection lost, reconnecting\nyour seat is kept for {seconds} s",
    "reconnected": "reconnected",
    "resumed":     "reconnected\nyou are back in your seat",
    "resume_failed": "your old seat is gone\njoined as a new player",
    "duplicate":   "connected twice within 1 second\nplease try again",
    "busy":         "a round is running\npress Join round (j) to join it now",
    "start":       "game start! you are player {number}\n{total} players, guess {length} unique digits",
    "joined":      "you joined the running round! you are player {number}\n{total} players, guess {length} unique digits",
    "already_playing": "you are already in this round",
    "not_started": "the round has not started",
    "not_joined":  "you are not in this round\npress Join round (j) to join it",
    "already_won": "you already got it\nwait for the others",
    "result":      "{guess} {result}",
    "too_fast":    "too fast\nwait {wait} s before guessing again",
    "win":         "you got it!",
    "someone_won": "{player} got it!\n{winners}/{total} done, the rest can keep guessing",
    "round_end":   "round over, {winners}/{total} got it, answer {ans}\npress Enter (j) for the next round",
    "round_stopped": "the host ended this round, answer {ans}\n{winners}/{total} got it, press Enter (j) for the next round",
    "round_timeout": "time is up! answer {ans}\n{winners}/{total} got it, press Enter (j) for the next round",
    "time_warning": "{seconds} seconds left!",
    "kicked":      "you were removed by the host\nyou can connect again",
    "mode_changed": "the host switched to {mode}\nconnect again with {mode}",
    "confirm_x":   "type x again within {seconds} s to leave this round",
    "confirm_q":   "type q again within {seconds} s to disconnect",
    "named":       "your name is now {name}",
    "name_cleared": "your name was cleared",
    "name_taken":  "this name is already taken",
    "name_too_long": "a name can have at most {max} characters",
    "name_invalid": "a name cannot contain control characters",
    "name_reserved": "this looks like a player number, pick another name",
    "name_locked": "you cannot change your name during this round\ntry again after it ends",
}


def render_kind(kind: str, info: dict, lang: str = EN) -> str:
    if "number" in info:
        info = info | {"player": player_label(int(info["number"]), str(info.get("name", "")), lang == ZH)}
    if kind == "named" and not info.get("name"):
        kind = "name_cleared"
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
