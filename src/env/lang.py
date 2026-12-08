import ctypes
import locale
import sys

from env.config_file import load_json, update_json
from interface.messages import EN, ZH

LANGS = (ZH, EN)
LANG_FLAG = "--lang"
# Windows 語系代碼的低 10 位是主要語言 0x04 是中文
PRIMARY_MASK, CHINESE_PRIMARY = 0x3FF, 0x04


def system_lang() -> str:
    if sys.platform == "win32":
        try:
            if ctypes.windll.kernel32.GetUserDefaultUILanguage() & PRIMARY_MASK == CHINESE_PRIMARY:
                return ZH
        except (AttributeError, OSError):
            pass
    name = (locale.getlocale()[0] or "").lower()
    return ZH if name.startswith(("zh", "chinese")) else EN


def other_lang(lang: str) -> str:
    return EN if lang == ZH else ZH


def remember_lang(lang: str) -> None:
    update_json({"lang": lang})


# 命令列有指定就用並記住 否則用上次選的 都沒有就跟系統語言
def pick_lang(choice: str | None = None) -> str:
    if choice in LANGS:
        remember_lang(choice)
        return choice
    saved = load_json().get("lang")
    return saved if saved in LANGS else system_lang()


# 從命令列參數取出 --lang xx 其他參數照原本順序回傳 值不對時回傳空字串
def split_lang_arg(args: list[str]) -> tuple[list[str], str | None]:
    if LANG_FLAG not in args:
        return args, None
    index = args.index(LANG_FLAG)
    value = args[index + 1] if index + 1 < len(args) else ""
    return args[:index] + args[index + 2:], value if value in LANGS else ""
