<p align="center">
  <img src="./docs/icon.png" alt="1A2B" width="128" height="128" />
</p>

# 1A2B

![Language: Python](https://img.shields.io/badge/Language-Python-3776AB?logo=python&logoColor=white)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv&logoColor=white)
![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0078D4)
[![Release](https://img.shields.io/github/v/release/Andy-0614/ICN_Group5)](https://github.com/Andy-0614/ICN_Group5/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

多人連線的 1A2B 猜數字遊戲。不使用 Python 的 `socket` 模組，用 Winsock（ws2_32）從頭實作 socket。Server 與 Client 都有 cli、app、web 三種介面，任何介面之間都能互相連線。

<p align="center">
  <img src="docs/demo/demo.gif" alt="demo" width="320" />
</p>

<details><summary>展開查看示例圖</summary>

| 大廳 | 鍵盤 | 筆記 | 觀看 |
| --- | --- | --- | --- |
| ![lobby](docs/demo/lobby.png) | ![keypad](docs/demo/keypad.png) | ![note](docs/demo/note.png) | ![watch](docs/demo/watch.png) |

</details>

## 功能

- **多人比賽**：連線後直接按準備，所有人都準備好回合才會開始，最後一位的按鈕會變成「遊戲開始」，大家同時猜同一組答案。
- **重新加入**：中途退出的人，在這一場結束前可以按「重新加入」回來，編號與紀錄照舊。
- **觀看別人**：自己猜完、退出或這一場結束後，可以點玩家編號看他的猜測過程，對方每猜一次就會更新，再點一次同一個編號就隱藏。
- **規則說明**：右上角的問號按鈕會跳出規則：A 是數字對、位置也對，B 是數字對、但位置不對。
- **中英切換**：連線頁與大廳左上角的按鈕可以切換中文 / English，web 存在瀏覽器，app 存在 `config.json` 的 `lang`。介面文字集中在 `src/interface/ui_text.py`。
- **停止這一場**：有人中離卡住時，Server 監控頁按「停止這場遊戲」（終端機輸入 `stop`），所有人回到準備畫面。
- **讓所有人斷線**：人數對不上（例如別的裝置還掛著）時，監控頁按「讓所有人斷線」（終端機輸入 `kick`），清掉所有連線，玩家重新連線即可。
- **三種介面**：終端機（cli）、桌面視窗（app）、瀏覽器（web），Server 與 Client 可以任意搭配。
- **筆記格**：點一下標成可能的數字，點兩下標成不可能，再點一下清除。
- **猜測冷卻**：每次猜測之間有冷卻時間，避免連續亂猜。
- **公開架設**：web 模式可以透過區網、Cloudflare tunnel 或 ngrok 對外開放，手機掃 QR code 就能玩。
- **監控頁**：Server 端可以看到連線統計、排名與答案。

## 快速開始

需要 Windows 與 [uv](https://docs.astral.sh/uv/)。

```sh
uv sync
```

先開 Server，再開 Client：

```sh
uv run src/server.py
uv run src/client.py
```

### 執行模式

| 指令 | 說明 |
| --- | --- |
| `uv run src/server.py` | Server 終端機模式，等於 `cli` |
| `uv run src/server.py app` | Server 桌面監控視窗 |
| `uv run src/server.py web` | Server 網頁模式，等於 `web local` |
| `uv run src/server.py web cloudflare` | 用 Cloudflare tunnel 公開 |
| `uv run src/server.py web ngrok` | 用 ngrok 公開 |
| `uv run src/client.py` | Client 終端機模式，等於 `cli` |
| `uv run src/client.py app` | Client 桌面視窗 |
| `uv run src/client.py web [web_port]` | Client 網頁版，會自動開啟瀏覽器 |

### 終端機指令

| 輸入 | 動作 |
| --- | --- |
| `s` | 準備開始，再按一次取消 |
| 四位數字 | 猜答案 |
| `x` | 離開這一回合，回到大廳 |
| `r` | 重新加入剛剛退出的這一回合 |
| `w` 加編號 | 看某位玩家的猜測過程，例如 `w2` |
| `q` | 離線 |

## 設定

- `config.json`：遊戲設定與執行狀態，沒有這個檔案時會用預設值，執行後會自動建立。可以調整 `len`（答案位數）、`guess_delay`（猜測冷卻秒數）、`port`（遊戲 port）、`web_port`、`server_web_port`。
- `.env`：公開架設用。把 `.env.example` 複製成 `.env` 再填值，`.env` 不會被 push。

## 文件

- [公開架設](docs/deploy.md)：區網、Cloudflare tunnel、ngrok 的設定步驟
- [開發筆記](docs/development.md)：專案規則與設計想法

## 更新內容

每一版的更新內容見 [Releases](https://github.com/Andy-0614/ICN_Group5/releases)。

## 授權

本專案使用 MIT 授權，詳見 [LICENSE](LICENSE)。
