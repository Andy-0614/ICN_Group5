# 公開架設 1A2B

對外開放只需要網頁模式。網頁玩家在 server 裡直接進遊戲，所以只要把網頁 port 開出去，遊戲 port `2026` 不用對外。

| 方法 | 需要帳號 | 網址固定 | 指令 |
| --- | --- | --- | --- |
| 同一個 Wi-Fi | 不用 | 區網 IP | `uv run src/server.py web local`（等於 `web`） |
| Cloudflare 快速 tunnel | 不用 | 每次不同 | `uv run src/server.py web cloudflare` |
| Cloudflare 具名 tunnel | Cloudflare 加自己的網域 | 固定 | `uv run src/server.py web cloudflare` |
| ngrok | ngrok 免費帳號 | 固定一個免費網域 | `uv run src/server.py web ngrok` |

啟動後 server 會印出玩家網址和監控頁網址，監控頁會自動打開，右側的 QR code 就是玩家網址，手機掃描即可遊玩。

## 準備

1. 安裝 [uv](https://docs.astral.sh/uv/)，在專案根目錄執行 `uv sync`。
2. 把 `.env.example` 複製成 `.env`。`server_token` 留空會自動產生。

`.env` 欄位：

| key | 用途 |
| --- | --- |
| `server_token` | 監控頁網址的 token，知道的人就能看到答案，不要外流 |
| `public_url` | 對外網址，例如 `https://1a2b.example.com`，QR code 會用它 |
| `NGROK_AUTHTOKEN` | ngrok 用 |
| `NGROK_DOMAIN` | ngrok 固定網域，例如 `xxx.ngrok-free.app` |
| `TUNNEL_TOKEN` | Cloudflare 具名 tunnel 用 |

## 同一個 Wi-Fi

```sh
uv run src/server.py web local
```

手機連不上時，用系統管理員開 cmd 執行一次：

```bat
netsh advfirewall firewall add rule name=1A2B-web dir=in action=allow protocol=TCP localport=80
```

## Cloudflare 快速 tunnel（最簡單）

```sh
uv run src/server.py web cloudflare
```

- 找不到 `cloudflared.exe` 時會自動從 Cloudflare 官方 GitHub 下載到 `tool/`。
- 啟動後會印出 `https://xxxx.trycloudflare.com/`，QR code 也會換成這個網址。
- 每次啟動網址都不一樣，適合臨時展示。

## Cloudflare 具名 tunnel（固定網址）

1. 網域要託管在 Cloudflare。
2. 到 Cloudflare Zero Trust → Networks → Tunnels → Create a tunnel，選 Cloudflared。
3. 複製畫面上指令裡 `--token` 後面那串，填進 `.env` 的 `TUNNEL_TOKEN`。
4. 在 Public Hostname 新增一筆，例如 `1a2b.example.com` → `http://localhost:80`。
5. `.env` 的 `public_url` 填 `https://1a2b.example.com`。
6. 執行 `uv run src/server.py web cloudflare`。

## ngrok

1. 到 <https://dashboard.ngrok.com/signup> 註冊。
2. 到 <https://dashboard.ngrok.com/get-started/your-authtoken> 複製 token，填進 `.env` 的 `NGROK_AUTHTOKEN`。
3. 到 Domains 頁領免費固定網域，填進 `NGROK_DOMAIN`（不填就每次隨機）。
4. 執行 `uv run src/server.py web ngrok`，找不到 `ngrok.exe` 時會自動下載到 `tool/`。

免費版 ngrok 第一次開網頁會出現 ngrok 的提醒頁，按 Visit Site 即可。

## 自動下載失敗時手動安裝

任選一種，裝完重開 cmd 讓 PATH 生效：

```bat
winget install --id Cloudflare.cloudflared
winget install --id Ngrok.Ngrok
```

或到官網下載 exe 後放進專案的 `tool/` 資料夾：

- cloudflared：<https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/>
- ngrok：<https://ngrok.com/download>

## 自己的伺服器或反向代理

已經有網域和反向代理（nginx、Caddy）時，代理到 `http://localhost:80`，並在 `.env` 填 `public_url`，然後執行 `uv run src/server.py web`。
代理要帶 `X-Forwarded-For` 或 `CF-Connecting-IP` header，server 才拿得到玩家真實 IP。

## 安全注意

- `.env` 已在 `.gitignore`，不要 commit。
- 監控頁網址含 `server_token`，只在自己電腦開。外流了就刪掉 `.env` 裡那行，重啟會產生新的。
- 關掉 server（Ctrl+C）時 tunnel 也會一起關。
