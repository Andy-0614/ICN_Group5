from interface.messages import fill

TEXT = {
    "welcome":     "已連線\n準備好就按準備",
    "lobby":       "已準備 {ready}/{connected} 人",
    "ready":       "你已準備\n等其他人準備 再按一次可以取消",
    "unready":     "已取消準備",
    "forfeit":     "你已退出這一場\n本場結束前 可以按重新加入回來",
    "rejoin":      "你回到這一場了 你是 {number} 號玩家",
    "cannot_rejoin": "現在沒有可以重新加入的場次",
    "cannot_watch":  "自己猜完才能看別人",
    "not_playing": "你現在沒有在這一場遊戲中",
    "bye":         "你已離開",
    "kicked":      "伺服器讓所有人斷線了\n要玩請重新連線",
    "connecting":  "連線中 {target}",
    "bad_target":  "連線目標格式要像\n127.0.0.1:2026 或 https://xxx.ngrok-free.app",
    "connect_error": "連不上 {target}",
    "disconnected": "與 server 的連線中斷",
    "duplicate":   "1 秒內重複連線\n請稍後再試",
    "busy":        "遊戲進行中\n等這一場結束才能準備",
    "start":       "遊戲開始！你是 {number} 號玩家\n共 {total} 人 請猜 {length} 位不重複數字",
    "not_started": "遊戲還沒開始",
    "not_joined":  "你沒有參加這場\n請等下一場",
    "already_won": "你已經猜對了\n等其他人猜完",
    "result":      "{guess} {result}",
    "too_fast":    "猜太快了\n還要等 {wait} 秒才能再猜",
    "win":         "恭喜猜中！",
    "someone_won": "{number} 號玩家猜對了！\n目前 {winners}/{total} 人猜對 還沒猜對的可以繼續猜",
    "round_end":   "本場結束 共 {winners}/{total} 人猜對 答案是 {ans}\n按準備 加入下一場",
    "stopped":     "伺服器停止了這一場 答案是 {ans}\n按準備 加入下一場",
}

RESULT = {
    "must be all numbers": "只能輸入數字",
    "the length is wrong": "長度不對",
    "number cannot repeat": "數字不能重複",
}

STATUS = {
    "won": "已猜對",
    "left": "已離開",
    "playing": "猜題中",
}


def translate(kind: str, info: dict) -> str:
    if kind == "result":
        info = info | {"result": RESULT.get(info.get("result", ""), info.get("result", ""))}
    return fill(TEXT.get(kind), kind, info)
