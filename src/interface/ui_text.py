from interface.i18n_zh import STATUS as STATUS_ZH
from interface.messages import EN, ZH, fill

LANGS = (ZH, EN)
DEFAULT_LANG = ZH

UI = {
    ZH: {
        "lang_button":    "EN",
        "connect_label":  "連線目標",
        "connect":        "連線",
        "ready":          "準備",
        "cancel_ready":   "取消準備",
        "start_game":     "遊戲開始",
        "rejoin":         "重新加入",
        "in_progress":    "遊戲進行中",
        "watch_hint":     "點玩家編號 看他的猜測過程 再點一次隱藏",
        "watch_title":    "{number} 號玩家的猜測過程 再點一次隱藏",
        "player_chip":    "{number} 號",
        "chip_title":     "{status} 猜了 {guesses} 次",
        "to_note":        "左右滑 或點這裡 看筆記",
        "to_keypad":      "左右滑 或點這裡 回鍵盤",
        "keypad_title":   "鍵盤 (Tab)",
        "note_title":     "紀錄 (Tab)",
        "send_title":     "送出",
        "quit_title":     "退出這場 回到大廳",
        "menu_quit_ask":  "要退出這一場嗎？",
        "menu_quit":      "退出這場",
        "menu_offline_ask": "要離線嗎？",
        "menu_offline":   "離線",
        "menu_stay":      "繼續",
        "position":       "第{n}位",
        "marks_hint":     "點一下 是可能的數字\n點兩下 是不可能的數字\n已經有標記 再點一下就清除",
        "number":         "{number} 號玩家",
        "number_none":    "— 號玩家",
        "first":          "第一個猜對的玩家是 {first} 號",
        "winners":        "猜對 {winners}/{total}",
        "lobby":          "已準備 {ready}/{connected} 人",
    },
    EN: {
        "lang_button":    "中文",
        "connect_label":  "Server address",
        "connect":        "Connect",
        "ready":          "Ready",
        "cancel_ready":   "Cancel ready",
        "start_game":     "Start game",
        "rejoin":         "Rejoin",
        "in_progress":    "Round in progress",
        "watch_hint":     "Tap a player to see their guesses, tap again to hide",
        "watch_title":    "Player {number}'s guesses, tap again to hide",
        "player_chip":    "#{number}",
        "chip_title":     "{status}, {guesses} guesses",
        "to_note":        "Swipe or tap for notes",
        "to_keypad":      "Swipe or tap for keypad",
        "keypad_title":   "Keypad (Tab)",
        "note_title":     "Notes (Tab)",
        "send_title":     "Send",
        "quit_title":     "Leave this round",
        "menu_quit_ask":  "Leave this round?",
        "menu_quit":      "Leave round",
        "menu_offline_ask": "Disconnect?",
        "menu_offline":   "Disconnect",
        "menu_stay":      "Keep playing",
        "position":       "Digit {n}",
        "marks_hint":     "Tap once: possible digit\nTap twice: not this digit\nTap a marked cell to clear it",
        "number":         "Player {number}",
        "number_none":    "Player —",
        "first":          "First correct: player {first}",
        "winners":        "Correct {winners}/{total}",
        "lobby":          "Ready {ready}/{connected}",
    },
}

STATUS = {
    ZH: STATUS_ZH,
    EN: {"won": "got it", "left": "left", "playing": "guessing"},
}


def pick_lang(lang: str) -> str:
    return lang if lang in LANGS else DEFAULT_LANG


def ui(key: str, lang: str, **info) -> str:
    return fill(UI[pick_lang(lang)].get(key), key, info)


def next_lang(lang: str) -> str:
    return LANGS[(LANGS.index(pick_lang(lang)) + 1) % len(LANGS)]
