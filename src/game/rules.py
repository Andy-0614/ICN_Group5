import random
import re
import uuid
from collections.abc import Sequence

RESULT_PATTERN = re.compile(r"^\d+A\d+B$")
DIGITS = "0123456789"


# 1A2B 遊戲判斷
def check(val: str, ans: str, target_len: int) -> str:
    is_all_number = lambda s: s.isascii() and s.isdigit()
    is_ok_length = lambda s: len(s) == target_len
    is_no_repeat = lambda s: len(set(s)) == len(s)

    if not is_all_number(val):
        return "must be all numbers"
    elif not is_ok_length(val) or not is_ok_length(ans):
        return "the length is wrong"
    elif not is_no_repeat(val):
        return "number cannot repeat"

    a = sum(v == ans_c for v, ans_c in zip(val, ans))
    b = sum(v in ans for v in val) - a
    return f"{a}A{b}B"


# 生成題目
def gen_ans(target_len: int) -> str:
    return "".join(random.sample(DIGITS, target_len))


# 伺服器偵測連線的使用者
def gen_id() -> str:
    return uuid.uuid4().hex


# 空格不算重複
def duplicate_positions(digits: Sequence[str]) -> set[int]:
    return {index for index, digit in enumerate(digits) if digit and list(digits).count(digit) > 1}


def is_result(text: str) -> bool:
    return bool(RESULT_PATTERN.match(text))
