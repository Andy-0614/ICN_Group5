import pytest

import server_side.game_server as game_server
from env.net_config import DEFAULTS


# 測試不讀寫真正的 config.json、ICN_config.json 與 stats.json
@pytest.fixture(autouse=True)
def no_files(monkeypatch):
    monkeypatch.setattr(game_server, "update_json", lambda _: None)
    monkeypatch.setattr(game_server, "load_stats", dict)
    monkeypatch.setattr(game_server, "save_stats", lambda _: None)
    monkeypatch.setattr(game_server, "load_net_config", lambda: dict(DEFAULTS))
    monkeypatch.setattr(game_server, "save_net_config", lambda changes: dict(DEFAULTS) | changes)
