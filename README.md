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

- **多人比賽**：按「進入遊戲」再按「準備好？」，已進入的人都準備好，回合就會開始，大家同時猜同一組答案。沒進入遊戲的人不會擋住開局。
- **中途加入**：遊戲進行中按「加入戰局」就直接加入這一場，不用等下一局。退出這場的人也能再回來，號碼與猜測次數接續；已經猜對的人不能重複加入。
- **觀看別人**：自己猜完、退出、沒進這一場，或這一場結束後，可以點玩家編號看他的猜測過程，對方每猜一次就會更新，再點一次同一個編號就隱藏。還在猜的人不能看，避免洩漏提示。
- **規則說明**：畫面右上角的問號按鈕會跳出規則：A 是數字對、位置也對，B 是數字對、但位置不對。
- **玩家名字**：在大廳可以取名（選填，最多 12 字，不能和線上其他人重名，大小寫視為相同），沒取名就顯示「N 號玩家」。名字會記在本機，下次連線自動帶上；參加中的這場進行時不能改名。
- **三種介面**：終端機（cli）、桌面視窗（app）、瀏覽器（web），Server 與 Client 可以任意搭配。
- **輸入數字**：數字依序填進格子，點某一格只會清掉那一格，填滿或有重複數字時再按數字會從頭開始。
- **筆記格**：點一下標成可能的數字，點兩下標成不可能，再點一下清除。
- **猜測冷卻**：每次猜測之間有冷卻時間，避免連續亂猜。
- **公開架設**：web 模式可以透過區網、Cloudflare tunnel 或 ngrok 對外開放，手機掃 QR code 就能玩。
- **監控頁**：Server 端可以看到連線統計、排名、連線玩家與答案，也能強制結束本局、踢出玩家，或「讓所有人斷線」清掉沒在看的裝置（都要按兩次確認）。被踢出的玩家可以重新連線。
- **累積排行**：用名字記錄每個人跨場次的成績，依「猜對場數多 → 平均次數少 → 最佳成績少」排名，顯示在玩家大廳（前 5 名）與監控頁（前 20 名）。沒取名的人不記錄。紀錄存在 `stats.json`，主辦方可以在監控頁或終端機清除。
- **每局時間限制**：預設每局 10 分鐘，玩家畫面上方會倒數，剩 1 分鐘時提醒還在猜的人；時間到就跟強制結束一樣公開答案，沒猜完的人記成「未猜完」。主辦方可以在監控頁或終端機調整（從下一局開始生效），0 代表不限時。
- **中英文介面**：玩家與監控的網頁、app、終端機都可以切換中文或英文，預設跟系統或瀏覽器語言，選過會記住。
- **斷線重連**：意外斷線時 server 會保留位置（預設 60 秒），CLI 與 app 會自動重連並回到原本的編號與猜測紀錄；網頁重新整理或暫時關掉頁面也不會被當成離開。在大廳斷線的人會取消「已準備」，避免擋住其他人開局。監控頁會顯示「斷線中」。
- **防誤觸**：玩家離開這一場或離線都要在 3 秒內按兩次才算數，網頁大廳右上角的 ✕ 也一樣。
- **按鈕回饋**：按下去會縮小並下沉，滑鼠移上去會放大並稍微變暗，成功時按鈕文字會改成「已儲存」，不能按的按鈕被點到會左右抖動，鍵盤輸入數字時對應的按鍵也會一起按下。系統開啟「減少動態效果」時會關掉動畫，文字回饋保留。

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

### 介面語言

所有介面都有中文與英文，預設跟著系統（網頁跟著瀏覽器）的語言，選過一次就會記住：

- 網頁玩家頁與網頁監控頁：左上角或標題旁的「EN／中文」按鈕，記在瀏覽器
- 桌面 app 與 app 監控視窗：連線畫面與大廳左上角（監控視窗在標題旁）的「EN／中文」按鈕，記在 `config.json`
- 終端機：在指令後面加 `--lang en` 或 `--lang zh`，例如 `uv run src/client.py cli --lang en`、`uv run src/server.py app --lang zh`，同樣記在 `config.json`

### 終端機指令

| 輸入 | 動作 |
| --- | --- |
| `j` | 進入遊戲；遊戲進行中則直接加入這一場 |
| `s` | 準備好，再按一次取消準備 |
| `n 名字` | 取名或改名，只輸入 `n` 會清除名字 |
| 四位數字 | 猜答案 |
| `x` | 離開這一回合，回到大廳（3 秒內輸入兩次） |
| `q` | 離線（3 秒內輸入兩次） |

### Server 終端機指令

| 輸入 | 動作 |
| --- | --- |
| `end` | 強制結束本局（3 秒內輸入兩次），答案會公開給所有玩家 |
| `kickall` | 讓所有人斷線（3 秒內輸入兩次），包含沒在看的裝置，玩家可以馬上重新連線 |
| `time 分鐘` | 設定下一局的時間限制，例如 `time 5`；`time 0` 代表不限時，最多 120 分鐘 |
| `clear` | 清除累積排行（3 秒內輸入兩次） |
| `mode tcp` 或 `mode udp` | 切換傳輸協定（3 秒內輸入兩次），所有 socket 玩家會斷線，要用新協定重新連線 |
| `help` | 顯示指令 |

## 傳輸協定與延遲

Server 與 cli、app client 的連線可以用 **TCP** 或 **UDP**（網頁玩家走 HTTP，不受影響）。UDP 沒有連線：server 把每個來源地址當成一個玩家，client 先送 `hello` 報到；意外斷線時用 ping 與 pong 當心跳，靜默超過 10 秒（`UDP_IDLE_SECONDS`）就視為離線。UDP 不保證送達與順序，遊戲不做重送。

- 預設協定寫在 `ICN_config.json` 的 `ch3_p2_udp`（`false` 是 TCP，`true` 是 UDP）。
- Server 切換：監控頁（app 與網頁）的「傳輸協定」卡片按兩次，或終端機輸入 `mode udp` 兩次，或啟動時加 `--mode udp`。
- Client 切換：啟動時加 `--mode udp`，或連線目標前面加協定，例如 `udp://192.168.1.5:2026`、`tcp://192.168.1.5:2026`。協定不一致時連不上（UDP client 連 TCP server 會等 3 秒後失敗）。
- 切換協定會讓所有 socket 玩家斷線，他們會收到提示。

監控頁的玩家列會顯示課程投影片的網路數字，變數名稱格式是 `ch{n}_p{m}_名稱`（章、頁）。每個變數的出處、公式與量法見 [課程對照](docs/course_reference.md)，每個變數都可以在 `ICN_config.json` 的 `display` 單獨開關。

下圖標出這些變數在桌面監控視窗的位置（網頁監控頁的位置相同）：

![監控頁的網路變數位置](docs/demo/monitor_params.png)

網頁玩家與本機玩家沒有 ping，`dprop` 記為 0，也沒有 RTT 與遺失率。

## 設定

- `ICN_config.json`：網路設定，沒有這個檔案時用預設值。JSON 不能寫註解，欄位說明如下；其他網路數字是程式裡的常數：`LINK_RATE_MBPS`（鏈路速率 R，100 Mbps，`src/game/net_delay.py`）、`PING_SECONDS`（2 秒）與 `UDP_IDLE_SECONDS`（10 秒，都在 `src/interface/protocol.py`）。
  - `ch3_p2_udp`：`false` 是 TCP，`true` 是 UDP（第 3 章 p2）。
  - 其他每個 `ch{n}_p{m}_名稱` 變數各一個 `true` / `false`，決定這個數字要不要出現在監控頁。每位玩家的下一行，會把開啟的變數畫成一排小數字（`ch1_p56_dtotal` 較深較粗），滑鼠移到數字上才浮出「變數名稱 = 值」，例如 `ch1_p67_loss = 0.0 %`。「傳輸協定」卡片的浮動字是 `ch3_p2_udp = false (TCP)`。

- `config.json`：遊戲設定與執行狀態，沒有這個檔案時會用預設值，執行後會自動建立。可以調整 `len`（答案位數）、`guess_delay`（猜測冷卻秒數）、`port`（遊戲 port）、`web_port`、`server_web_port`、`reconnect_grace`（斷線保留位置的秒數，0 代表不保留）、`time_limit`（每局時間限制的秒數，0 代表不限時）、`lang`（app 與終端機的介面語言，`zh` 或 `en`）。
- `stats.json`：累積排行的紀錄，第一次有人完成一場時自動建立，已加進 `.gitignore`。
- `.env`：公開架設用。把 `.env.example` 複製成 `.env` 再填值，`.env` 不會被 push。

## 文件

- [公開架設](docs/deploy.md)：區網、Cloudflare tunnel、ngrok 的設定步驟
- [課程對照](docs/course_reference.md)：監控頁的網路數字與 TCP / UDP 對應課程哪一章哪一頁
- [開發筆記](docs/development.md)：專案規則與設計想法

## 更新內容

每一版的更新內容見 [Releases](https://github.com/Andy-0614/ICN_Group5/releases)。

## 授權

本專案使用 MIT 授權，詳見 [LICENSE](LICENSE)。
