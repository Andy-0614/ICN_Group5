from interface.messages import fill

TEXT = {
    "welcome":     "已連線\n按下進入遊戲 加入下一場",
    "lobby":       "已進入 {entered}/{connected} 人  已準備 {ready}/{connected} 人",
    "entered":     "你已進入遊戲\n所有人都按下開始 遊戲才會開始",
    "ready":       "你已準備\n等待其他人按下開始 再按一次可以取消",
    "unready":     "已取消準備",
    "not_entered": "要先進入遊戲\n才能開始",
    "forfeit":     "你已退出這一場\n等本場結束後 可以進入下一場",
    "not_playing": "你現在沒有在這一場遊戲中",
    "bye":         "你已離開",
    "connecting":  "連線中 {target}",
    "bad_target":  "連線目標格式要像\n127.0.0.1:2026 或 https://xxx.ngrok-free.app",
    "connect_error": "連不上 {target}",
    "disconnected": "與 server 的連線中斷",
    "duplicate":   "1 秒內重複連線\n請稍後再試",
    "busy":        "遊戲進行中\n要等所有人猜完或離開才能開始下一場",
    "start":       "遊戲開始！你是 {number} 號玩家\n共 {total} 人 請猜 {length} 位不重複數字",
    "not_started": "遊戲還沒開始",
    "not_joined":  "你沒有參加這場\n請等下一場",
    "already_won": "你已經猜對了\n等其他人猜完",
    "result":      "{guess} {result}",
    "too_fast":    "猜太快了\n還要等 {wait} 秒才能再猜",
    "win":         "恭喜猜中！",
    "someone_won": "{number} 號玩家猜對了！\n目前 {winners}/{total} 人猜對 還沒猜對的可以繼續猜",
    "round_end":   "本場結束 共 {winners}/{total} 人猜對 答案是 {ans}\n按下進入遊戲 加入下一場",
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
