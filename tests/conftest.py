import pytest

import server_side.game_server as game_server


# 測試不讀寫真正的 config.json 與 stats.json
@pytest.fixture(autouse=True)
def no_files(monkeypatch):
    monkeypatch.setattr(game_server, "update_json", lambda _: None)
    monkeypatch.setattr(game_server, "load_stats", lambda: {})
    monkeypatch.setattr(game_server, "save_stats", lambda _: None)
