# ReadME

[![release](https://img.shields.io/badge/release-v0.1.0-d9915c)](https://github.com/Andy-0614/ICN_Group5/releases/tag/v0.1.0) [![license](https://img.shields.io/badge/license-MIT-e8c7a2)](LICENSE) ![python](https://img.shields.io/badge/python-3.14-4a3a2e)

## 示範

![demo](docs/demo/demo.gif)

<details><summary>展開查看示例圖</summary>

| 大廳 | 鍵盤 | 筆記 |
| --- | --- | --- |
| ![lobby](docs/demo/lobby.png) | ![keypad](docs/demo/keypad.png) | ![note](docs/demo/note.png) |

</details>

## Format

禁止魔法數字
要在上面 define

## Rule

based on create your socket from scratch my answer is no for using node:net

我的解讀是在 python 禁用 socket 所以我用 ws2 實作 mysocket

## Game

做一個 1a2b 的遊戲

client 用 cli 傳送四位數字

然後 server 回傳幾A幾B

直到猜對

( 可以多人比賽 )

後續可以加上 GUI

## Path

Python uv 3.14
use uv add

## 把 .env.example 重新命名成 .env 

填入資料 就可以自己架設

## run

uv run src/server.py == uv run src/server.py cli
uv run src/server.py app

uv run src/server.py web == uv run src/server.py web local
uv run src/server.py web cloudflare
uv run src/server.py web ngrok

公開架設方法見 docs/deploy.md

uv run src/client.py == uv run src/client.py cli
uv run src/client.py web
uv run src/client.py app

## 快速開始

```
uv sync
uv run src/server.py [cli|app|web]
uv run src/client.py [cli|app|web]
```

## 公開架設

見 [docs/deploy.md](docs/deploy.md)

## 更新內容

每一版的更新內容見 [Releases](https://github.com/Andy-0614/ICN_Group5/releases)
