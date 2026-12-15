import time
from typing import TYPE_CHECKING

from env.net_config import parse_mode
from game.time_limit import MAX_MINUTES, TIME_COMMAND, parse_minutes
from input.confirm_guard import CONFIRM_SECONDS, ConfirmGuard
from interface.messages import EN
from interface.ui_text import ui
from output import terminal_log

if TYPE_CHECKING:
    from server_side.game_server import GameServer

END_COMMAND = "end"
CLEAR_COMMAND = "clear"
KICK_ALL_COMMAND = "kickall"
MODE_COMMAND = "mode"


# mode tcp / mode udp 輸入兩次才切換 因為會讓所有 socket 玩家斷線
def switch_mode(server: GameServer, guard: ConfirmGuard, argument: str, lang: str) -> None:
    mode = parse_mode(argument)
    if mode is None:
        show_help(lang)
    elif mode == server.mode:
        terminal_log.info("server", ui("mode_same", lang, mode=mode))
    elif guard.confirm(f"{MODE_COMMAND}:{mode}"):
        server.set_mode(mode)
    else:
        terminal_log.info("server", ui("mode_again", lang, mode=mode.lower(), seconds=CONFIRM_SECONDS))


def show_help(lang: str) -> None:
    terminal_log.info("server", ui("monitor_help", lang, max=MAX_MINUTES))


# server 終端機指令 沒有可讀的終端機時就只是等待
def run(server: GameServer, lang: str = EN) -> None:
    show_help(lang)
    guard = ConfirmGuard()
    try:
        while True:
            handle(server, guard, input().strip().lower(), lang)
    except EOFError:
        while True:
            time.sleep(1)


def handle(server: GameServer, guard: ConfirmGuard, command: str, lang: str = EN) -> None:
    if not command:
        return
    head, _, argument = command.partition(" ")
    if head == TIME_COMMAND:
        minutes = parse_minutes(argument)
        if minutes is None or not server.set_time_limit(minutes):
            show_help(lang)
        return
    if head == MODE_COMMAND:
        switch_mode(server, guard, argument, lang)
        return
    if command == CLEAR_COMMAND:
        if guard.confirm(CLEAR_COMMAND):
            server.clear_leaderboard()
        else:
            terminal_log.info("server", ui("clear_again", lang, seconds=CONFIRM_SECONDS))
        return
    if command == KICK_ALL_COMMAND:
        if guard.confirm(KICK_ALL_COMMAND):
            server.kick_all()
        else:
            terminal_log.info("server", ui("kick_all_again", lang, seconds=CONFIRM_SECONDS))
        return
    if command != END_COMMAND:
        show_help(lang)
    elif not server.game.on:
        terminal_log.info("server", ui("no_round", lang))
    elif not guard.confirm(END_COMMAND):
        terminal_log.info("server", ui("end_again", lang, seconds=CONFIRM_SECONDS))
    else:
        server.force_end()
