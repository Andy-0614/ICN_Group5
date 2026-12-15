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

[English](#english) | [繁體中文](#繁體中文)

<p align="center">
  <img src="docs/demo/demo.gif" alt="demo" width="320" />
</p>

<details><summary>Screenshots / 示例圖</summary>

| Lobby | Keypad | Notes | Watch |
| --- | --- | --- | --- |
| ![lobby](docs/demo/lobby.png) | ![keypad](docs/demo/keypad.png) | ![note](docs/demo/note.png) | ![watch](docs/demo/watch.png) |

</details>

## English

A multiplayer 1A2B (Bulls and Cows) number guessing game. It does not use Python's `socket` module: sockets are built from scratch on Winsock (ws2_32). Server and client each come with cli, app and web interfaces, and any interface can connect to any other. Connections run over TCP or UDP.

### Features

- **Multiplayer rounds**: press Enter, then Ready?; when everyone who entered is ready the round starts and all players guess the same answer at the same time. Players who did not enter never block a start.
- **Join mid-round**: press Join round while a round is running to jump in. Players who left can come back with their number and guess count kept; players who already got it cannot join again.
- **Watch others**: after you finish, leave, did not take part, or the round is over, tap a player's number to see their guesses (it updates on every guess); tap again to hide. Players who are still guessing cannot be watched, so no hints leak.
- **Rules**: the question mark button at the top right explains it: A is the right digit in the right place, B is the right digit in the wrong place.
- **Player names**: set a name in the lobby (optional, up to 12 characters, unique among online players, case-insensitive). Without one you show up as "player N". The name is saved locally and reused on the next connection; it cannot be changed during a round you are in.
- **Three interfaces**: terminal (cli), desktop window (app) and browser (web), in any server/client combination.
- **Digit entry**: digits fill the boxes in order; tapping a box clears only that box; typing again when full or when a digit repeats starts over.
- **Notes grid**: tap once for a possible digit, twice for an impossible one, again to clear.
- **Guess cooldown**: a cooldown between guesses stops spamming.
- **Public hosting**: web mode can be opened through the LAN, a Cloudflare tunnel or ngrok; phones join by scanning a QR code.
- **Monitor page**: the server shows connection stats, ranking, connected players and the answer, and can end the round, kick a player, or disconnect everyone (all need two taps).
- **All-time leaderboard**: results are kept per name across rounds and ranked by rounds solved (more first), average guesses (fewer first), then best result. Shown in the lobby (top 5) and the monitor (top 20). Players without a name are not recorded. Stored in `stats.json`; the host can clear it from the monitor or terminal.
- **Round time limit**: 10 minutes by default with a countdown on the player screen and a warning at 1 minute left; at time up the answer is revealed like a forced end and unfinished players are marked "not finished". The host changes it from the monitor or terminal (applies from the next round); 0 means no limit.
- **Chinese and English UI**: player and monitor pages, app and terminal can all switch between Chinese and English. The default follows the system or browser language and your choice is remembered.
- **Reconnect**: after an accidental disconnect the server keeps your seat (60 seconds by default); cli and app reconnect automatically and return to the same number and guesses. Reloading or briefly closing a web page does not count as leaving. Players who drop in the lobby lose their "ready" so they cannot block the start. The monitor shows "offline".
- **Misclick guard**: leaving a round or going offline needs two presses within 3 seconds, and so does the lobby ✕ on the web.
- **Button feedback**: buttons shrink and sink when pressed, grow and darken a little on hover, the label turns into "Saved" on success, disabled buttons shake when tapped, and on-screen keys press down with the keyboard. With "reduce motion" turned on in the system, animations are off and the text feedback stays.
- **TCP or UDP**: pick the transport in `ICN_config.json` or from the monitor, see Transport and delay below.

### Quick start

Needs Windows and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
```

Start the server first, then the client:

```sh
uv run src/server.py
uv run src/client.py
```

#### Run modes

| Command | Description |
| --- | --- |
| `uv run src/server.py` | Server in the terminal, same as `cli` |
| `uv run src/server.py app` | Server desktop monitor window |
| `uv run src/server.py web` | Server web mode, same as `web local` |
| `uv run src/server.py web cloudflare` | Publish through a Cloudflare tunnel |
| `uv run src/server.py web ngrok` | Publish through ngrok |
| `uv run src/client.py` | Client in the terminal, same as `cli` |
| `uv run src/client.py app` | Client desktop window |
| `uv run src/client.py web [web_port]` | Client web page, opens the browser automatically |

#### Interface language

Every interface has Chinese and English. The default follows the system (the browser for web) and your choice is remembered:

- Web player and web monitor pages: the "EN / 中文" button at the top left or next to the title, remembered in the browser.
- Desktop app and app monitor window: the "EN / 中文" button at the top left of the connect screen and lobby (next to the title in the monitor), remembered in `config.json`.
- Terminal: add `--lang en` or `--lang zh`, for example `uv run src/client.py cli --lang en` or `uv run src/server.py app --lang zh`; also remembered in `config.json`.

#### Terminal commands

| Input | Action |
| --- | --- |
| `j` | Enter the game; joins the running round directly if one is on |
| `s` | Ready; press again to cancel |
| `n NAME` | Set or change your name; `n` alone clears it |
| four digits | Guess the answer |
| `x` | Leave this round and go back to the lobby (twice within 3 seconds) |
| `q` | Disconnect (twice within 3 seconds) |

#### Server terminal commands

| Input | Action |
| --- | --- |
| `end` | Force-end the round (twice within 3 seconds); the answer is shown to everyone |
| `kickall` | Disconnect everyone (twice within 3 seconds), including idle devices; they can reconnect right away |
| `time MINUTES` | Set the time limit for the next round, e.g. `time 5`; `time 0` means no limit, at most 120 minutes |
| `clear` | Clear the all-time leaderboard (twice within 3 seconds) |
| `mode tcp` or `mode udp` | Switch the transport (twice within 3 seconds); all socket players are disconnected and must reconnect with the new transport |
| `help` | Show the commands |

### Transport and delay

Server and cli/app clients can talk over **TCP** or **UDP** (web players use HTTP and are not affected). UDP has no connection: the server treats each source address as one player and the client first sends `hello` to check in; ping and pong double as a heartbeat, and a peer silent for more than 10 seconds (`UDP_IDLE_SECONDS`) is treated as offline. UDP does not guarantee delivery or order, and the game does not retransmit.

- The default transport is `ch3_p2_udp` in `ICN_config.json` (`false` is TCP, `true` is UDP).
- Server switch: tap the Protocol card on the monitor (app or web) twice, type `mode udp` twice in the terminal, or start with `--mode udp`.
- Client switch: start with `--mode udp`, or put the protocol in front of the target, e.g. `udp://192.168.1.5:2026` or `tcp://192.168.1.5:2026`. A mismatch cannot connect (a UDP client against a TCP server fails after 3 seconds).
- Switching disconnects every socket player, and they get a notice.

Under the "Status" cell of each player the monitor shows two everyday numbers: delay (`ch1_p56_dtotal`, bold) and packet loss (`ch1_p67_loss`). Hover over one to see `variable = value` plus the other course numbers (`dproc`, `dqueue`, `dtrans`, `dprop`, RTT, traffic intensity, throughput). Variable names follow `ch{n}_p{m}_name` (chapter, slide page); sources, formulas and how each is measured are in [Course reference](docs/course_reference.md).

The picture below is the desktop monitor window; the dark labels show what pops up when the mouse is over a number (the web monitor is the same):

![Where the network variables are on the monitor](docs/demo/monitor_params.png)

Web players and the host's own player have no ping, so `dprop` is 0 and they have no RTT or loss numbers.

### Settings

- `ICN_config.json`: network settings; defaults are used if the file is missing. JSON cannot hold comments, so the fields are explained here. Other network numbers are constants in the code: `LINK_RATE_MBPS` (link rate R, 100 Mbps, `src/game/net_delay.py`), `PING_SECONDS` (2 seconds) and `UDP_IDLE_SECONDS` (10 seconds, both in `src/interface/protocol.py`).
  - `ch3_p2_udp`: `false` is TCP, `true` is UDP (Chapter 3, p2).
  - Every other `ch{n}_p{m}_name` variable has a `true` / `false` switch that decides whether the number appears in the hover text; set all of them to `false` to hide delay and loss. The hover text of the Protocol card is `ch3_p2_udp = false (TCP)`.
- `config.json`: game settings and run state; defaults are used if it is missing and it is created on the first run. You can change `len` (answer length), `guess_delay` (guess cooldown in seconds), `port` (game port), `web_port`, `server_web_port`, `reconnect_grace` (seconds a seat is kept after a disconnect, 0 keeps nothing), `time_limit` (round time limit in seconds, 0 means none) and `lang` (UI language of the app and terminal, `zh` or `en`).
- `stats.json`: the all-time leaderboard, created when the first round is finished and listed in `.gitignore`.
- `.env`: for public hosting. Copy `.env.example` to `.env` and fill it in; `.env` is never pushed.

### Documents

- [Public hosting](docs/deploy.md): LAN, Cloudflare tunnel and ngrok steps (in Chinese)
- [Course reference](docs/course_reference.md): which chapter and slide page each network number and TCP / UDP comes from
- [Development notes](docs/development.md): project rules and design ideas (in Chinese)

### Changelog

Release notes for every version are on [Releases](https://github.com/Andy-0614/ICN_Group5/releases).

### License

This project is released under the MIT license, see [LICENSE](LICENSE).

## 繁體中文

多人連線的 1A2B 猜數字遊戲，連線可選 TCP 或 UDP。不使用 Python 的 `socket` 模組，用 Winsock（ws2_32）從頭實作 socket。Server 與 Client 都有 cli、app、web 三種介面，任何介面之間都能互相連線。

### 功能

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

### 快速開始

需要 Windows 與 [uv](https://docs.astral.sh/uv/)。

```sh
uv sync
```

先開 Server，再開 Client：

```sh
uv run src/server.py
uv run src/client.py
```

#### 執行模式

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

#### 介面語言

所有介面都有中文與英文，預設跟著系統（網頁跟著瀏覽器）的語言，選過一次就會記住：

- 網頁玩家頁與網頁監控頁：左上角或標題旁的「EN／中文」按鈕，記在瀏覽器
- 桌面 app 與 app 監控視窗：連線畫面與大廳左上角（監控視窗在標題旁）的「EN／中文」按鈕，記在 `config.json`
- 終端機：在指令後面加 `--lang en` 或 `--lang zh`，例如 `uv run src/client.py cli --lang en`、`uv run src/server.py app --lang zh`，同樣記在 `config.json`

#### 終端機指令

| 輸入 | 動作 |
| --- | --- |
| `j` | 進入遊戲；遊戲進行中則直接加入這一場 |
| `s` | 準備好，再按一次取消準備 |
| `n 名字` | 取名或改名，只輸入 `n` 會清除名字 |
| 四位數字 | 猜答案 |
| `x` | 離開這一回合，回到大廳（3 秒內輸入兩次） |
| `q` | 離線（3 秒內輸入兩次） |

#### Server 終端機指令

| 輸入 | 動作 |
| --- | --- |
| `end` | 強制結束本局（3 秒內輸入兩次），答案會公開給所有玩家 |
| `kickall` | 讓所有人斷線（3 秒內輸入兩次），包含沒在看的裝置，玩家可以馬上重新連線 |
| `time 分鐘` | 設定下一局的時間限制，例如 `time 5`；`time 0` 代表不限時，最多 120 分鐘 |
| `clear` | 清除累積排行（3 秒內輸入兩次） |
| `mode tcp` 或 `mode udp` | 切換傳輸協定（3 秒內輸入兩次），所有 socket 玩家會斷線，要用新協定重新連線 |
| `help` | 顯示指令 |

### 傳輸協定與延遲

Server 與 cli、app client 的連線可以用 **TCP** 或 **UDP**（網頁玩家走 HTTP，不受影響）。UDP 沒有連線：server 把每個來源地址當成一個玩家，client 先送 `hello` 報到；意外斷線時用 ping 與 pong 當心跳，靜默超過 10 秒（`UDP_IDLE_SECONDS`）就視為離線。UDP 不保證送達與順序，遊戲不做重送。

- 預設協定寫在 `ICN_config.json` 的 `ch3_p2_udp`（`false` 是 TCP，`true` 是 UDP）。
- Server 切換：監控頁（app 與網頁）的「傳輸協定」卡片按兩次，或終端機輸入 `mode udp` 兩次，或啟動時加 `--mode udp`。
- Client 切換：啟動時加 `--mode udp`，或連線目標前面加協定，例如 `udp://192.168.1.5:2026`、`tcp://192.168.1.5:2026`。協定不一致時連不上（UDP client 連 TCP server 會等 3 秒後失敗）。
- 切換協定會讓所有 socket 玩家斷線，他們會收到提示。

監控頁每位玩家的「狀態」那一格下面，會顯示兩個常用的數字：延遲（`ch1_p56_dtotal`，粗體）與掉封包（`ch1_p67_loss`）。滑鼠移上去會浮出「變數名稱 = 值」，並列出其他課程數字（`dproc`、`dqueue`、`dtrans`、`dprop`、RTT、流量強度、吞吐量）。變數名稱格式是 `ch{n}_p{m}_名稱`（章、頁），出處、公式與量法見 [課程對照](docs/course_reference.md)。

下圖是桌面監控視窗，黑底標籤是滑鼠移到數字上時浮出的內容（網頁監控頁相同）：

![監控頁的網路變數位置](docs/demo/monitor_params.png)

網頁玩家與本機玩家沒有 ping，`dprop` 記為 0，也沒有 RTT 與遺失率。

### 設定

- `ICN_config.json`：網路設定，沒有這個檔案時用預設值。JSON 不能寫註解，欄位說明如下；其他網路數字是程式裡的常數：`LINK_RATE_MBPS`（鏈路速率 R，100 Mbps，`src/game/net_delay.py`）、`PING_SECONDS`（2 秒）與 `UDP_IDLE_SECONDS`（10 秒，都在 `src/interface/protocol.py`）。
  - `ch3_p2_udp`：`false` 是 TCP，`true` 是 UDP（第 3 章 p2）。
  - 其他每個 `ch{n}_p{m}_名稱` 變數各一個 `true` / `false`，決定這個數字要不要出現在浮動說明裡，全部設成 `false` 就不顯示延遲與掉封包。「傳輸協定」卡片的浮動字是 `ch3_p2_udp = false (TCP)`。

- `config.json`：遊戲設定與執行狀態，沒有這個檔案時會用預設值，執行後會自動建立。可以調整 `len`（答案位數）、`guess_delay`（猜測冷卻秒數）、`port`（遊戲 port）、`web_port`、`server_web_port`、`reconnect_grace`（斷線保留位置的秒數，0 代表不保留）、`time_limit`（每局時間限制的秒數，0 代表不限時）、`lang`（app 與終端機的介面語言，`zh` 或 `en`）。
- `stats.json`：累積排行的紀錄，第一次有人完成一場時自動建立，已加進 `.gitignore`。
- `.env`：公開架設用。把 `.env.example` 複製成 `.env` 再填值，`.env` 不會被 push。

### 文件

- [公開架設](docs/deploy.md)：區網、Cloudflare tunnel、ngrok 的設定步驟
- [課程對照](docs/course_reference.md)：監控頁的網路數字與 TCP / UDP 對應課程哪一章哪一頁
- [開發筆記](docs/development.md)：專案規則與設計想法

### 更新內容

每一版的更新內容見 [Releases](https://github.com/Andy-0614/ICN_Group5/releases)。

### 授權

本專案使用 MIT 授權，詳見 [LICENSE](LICENSE)。
