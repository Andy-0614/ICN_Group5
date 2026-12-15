from interface.messages import fill

TEXT = {
    "welcome":     "已連線\n按下進入遊戲開始玩",
    "lobby":       "已進入 {entered}/{connected} 人  已準備 {ready}/{entered} 人",
    "entered":     "你已進入遊戲\n準備好了就按「準備好？」",
    "ready":       "你已準備\n已進入的人都準備好就開始 再按一次可以取消",
    "unready":     "已取消準備",
    "not_entered": "要先進入遊戲\n才能準備",
    "forfeit":     "你已退出這一場\n按「加入戰局」可以再回到這場",
    "not_playing": "你現在沒有在這一場遊戲中",
    "cannot_watch": "自己猜完才能看別人",
    "bye":         "你已離開",
    "connecting":  "連線中 {target}",
    "bad_target":  "連線目標格式要像\n127.0.0.1:2026 或 https://xxx.ngrok-free.app",
    "connect_error": "連不上 {target}",
    "disconnected": "與 server 的連線中斷",
    "reconnecting": "連線中斷，正在重新連線\n位置會保留 {seconds} 秒",
    "reconnected": "已重新連線",
    "resumed":     "已重新連線\n回到原本的位置",
    "resume_failed": "原本的位置已經不在了\n以新玩家身分加入",
    "duplicate":   "1 秒內重複連線\n請稍後再試",
    "busy":        "遊戲進行中\n按「加入戰局」直接加入這場",
    "start":       "遊戲開始！你是 {number} 號玩家\n共 {total} 人 請猜 {length} 位不重複數字",
    "joined":      "你已加入進行中的這場！你是 {number} 號玩家\n共 {total} 人 請猜 {length} 位不重複數字",
    "already_playing": "你已經在這場遊戲中",
    "not_started": "遊戲還沒開始",
    "not_joined":  "你沒有參加這場\n按「加入戰局」就能加入",
    "already_won": "你已經猜對了\n等其他人猜完",
    "result":      "{guess} {result}",
    "too_fast":    "猜太快了\n還要等 {wait} 秒才能再猜",
    "win":         "恭喜猜中！",
    "someone_won": "{player} 猜對了！\n目前 {winners}/{total} 人猜對 還沒猜對的可以繼續猜",
    "round_end":   "本場結束 共 {winners}/{total} 人猜對 答案是 {ans}\n按下進入遊戲 加入下一場",
    "round_stopped": "主辦方結束了這場 答案是 {ans}\n共 {winners}/{total} 人猜對 按下進入遊戲 加入下一場",
    "round_timeout": "時間到！答案是 {ans}\n共 {winners}/{total} 人猜對 按下進入遊戲 加入下一場",
    "time_warning": "只剩 {seconds} 秒！",
    "kicked":      "你已被主辦方請出\n可以重新連線",
    "mode_changed": "主辦方已改用 {mode}\n請用 {mode} 重新連線",
    "confirm_x":   "{seconds} 秒內再輸入一次 x 才會退出這場",
    "confirm_q":   "{seconds} 秒內再輸入一次 q 才會離線",
    "named":       "你的名字是 {name}",
    "name_cleared": "已清除名字",
    "name_taken":  "此名稱已被使用",
    "name_too_long": "名字最多 {max} 個字",
    "name_invalid": "名字不能包含控制字元",
    "name_reserved": "這個名字跟玩家編號太像了 請換一個",
    "name_locked": "這場進行中不能改名\n本場結束後再改",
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
    "unfinished": "未猜完",
}

PLAYER_STATUS = {
    "lobby": "大廳",
    "entered": "已進入",
    "ready": "已準備",
    "playing": "猜題中",
    "won": "已猜對",
    "forfeit": "已退出",
    "offline": "斷線中",
}


def translate(kind: str, info: dict) -> str:
    if kind == "result":
        info = info | {"result": RESULT.get(info.get("result", ""), info.get("result", ""))}
    return fill(TEXT.get(kind), kind, info)
