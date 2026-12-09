import math

SECONDS_PER_MINUTE = 60
WARNING_SECONDS = 60
MAX_MINUTES = 120
TIME_COMMAND = "time"


# 倒數顯示成 分:秒 例如 9:05
def clock_text(seconds: float) -> str:
    total = max(0, math.ceil(seconds))
    return f"{total // SECONDS_PER_MINUTE}:{total % SECONDS_PER_MINUTE:02d}"


# 主辦方輸入的分鐘數 0 代表不限時 不合法就回傳 None
def parse_minutes(text: object) -> int | None:
    try:
        minutes = int(str(text).strip())
    except ValueError:
        return None
    return minutes if 0 <= minutes <= MAX_MINUTES else None
