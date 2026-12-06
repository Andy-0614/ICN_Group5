import json


def encode(kind: str, info: dict) -> str:
    return json.dumps({"kind": kind, **info}, ensure_ascii=False)


def decode(text: str) -> tuple[str, dict]:
    data = json.loads(text)
    kind = str(data.pop("kind"))
    return kind, data
