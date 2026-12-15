# Course reference / 課程對照

[English](#english) | [繁體中文](#繁體中文)

## English

This project is a course project for **Introduction to Computer Networks (ICN), 2026 Fall**. The network numbers shown on the server monitor and the TCP / UDP mode come from what we learned in this course. This page lists where each one comes from, so the instructor can check it.

Sources:

- Lecture slides `Chapter_{n}_v8.0-M_I-M365-ICN-2026F.pdf` (Chapter 1 to 3 used here). Page numbers below are slide page numbers.
- Textbook: *Computer Networking: A Top-Down Approach*, Kurose and Ross.

Variable names follow `ch{n}_p{m}_name`: chapter `n`, slide page `m`.

| Variable | Slide | What we show | How the app measures it |
| --- | --- | --- | --- |
| `ch1_p55_dproc` | Ch1 p55, Packet delay: four sources | Nodal processing delay | Time the server spends handling one message from the player |
| `ch1_p55_dqueue` | Ch1 p55 | Queueing delay | Time a message waits in the player's outbox before it is sent |
| `ch1_p56_dtrans` | Ch1 p56 | Transmission delay `L / R` | `L` is the message size in bits (plus 4 bytes of length field for TCP or 8 bytes of UDP header), `R` is `LINK_RATE_MBPS` (100 Mbps) |
| `ch1_p56_dprop` | Ch1 p56 | Propagation delay | Half of the RTT measured with ping and pong |
| `ch1_p56_dtotal` | Ch1 p56 | `dnodal = dproc + dqueue + dtrans + dprop` | Sum of the four rounded numbers, in ms |
| `ch1_p60_intensity` | Ch1 p60, Packet queueing delay | Traffic intensity `La / R` | Bits sent to the player in the last 10 seconds, divided by `R` |
| `ch1_p67_loss` | Ch1 p67, Packet loss | Packet loss rate | Share of pings that never got a pong |
| `ch1_p70_throughput` | Ch1 p70, Throughput | Average bit rate | Bits sent to the player in the last 10 seconds, divided by 10 |
| `ch3_p90_estimated_rtt` | Ch3 p89-90, TCP round trip time, timeout | `EstimatedRTT` | EWMA of the ping RTT, `alpha = 0.125` |
| `ch3_p90_dev_rtt` | Ch3 p90 | `DevRTT` | EWMA of `abs(SampleRTT - EstimatedRTT)`, `beta = 0.25` |
| `ch3_p90_timeout` | Ch3 p90 | `TimeoutInterval = EstimatedRTT + 4 * DevRTT` | Computed from the two numbers above |

TCP and UDP mode (`ch3_p2_udp` in `ICN_config.json`) uses Chapter 2 (socket programming with UDP and TCP, p114 and p118) and Chapter 3 (connectionless transport UDP and connection-oriented transport TCP, p2 and p3). Sockets are built from scratch on Winsock, without Python's `socket` module.

`ICN_config.json` has a `true` / `false` switch for every variable above, so each number can be shown or hidden on the monitor. Under each player the monitor shows the enabled variables as a row of small numbers; hover over a number to see `variable = value`, for example `ch1_p67_loss = 0.0 %`. The Protocol card shows `ch3_p2_udp = false (TCP)` on hover. The `ch3_p2_udp` field (`false` = TCP, `true` = UDP, Chapter 3 p2) sets the transport mode.

Not shown: web players and the host's own player have no ping, so their `dprop` is 0 and they have no RTT or loss numbers.

## 繁體中文

這個專案是「計算機網路概論（ICN）2026 秋季班」的課程作業。伺服器監控頁顯示的網路數字，以及 TCP / UDP 模式，都來自這門課學到的內容。這一頁列出每個數字的出處，方便老師對照。

出處：

- 課程投影片 `Chapter_{n}_v8.0-M_I-M365-ICN-2026F.pdf`（用到第 1 到 3 章），下表的頁碼是投影片頁碼。
- 教科書：*Computer Networking: A Top-Down Approach*（Kurose 與 Ross）。

變數名稱格式是 `ch{n}_p{m}_名稱`：第 `n` 章、投影片第 `m` 頁。

| 變數 | 投影片 | 顯示的內容 | app 怎麼量 |
| --- | --- | --- | --- |
| `ch1_p55_dproc` | 第 1 章 p55，Packet delay: four sources | 節點處理延遲 | server 處理玩家一則訊息的時間 |
| `ch1_p55_dqueue` | 第 1 章 p55 | 佇列延遲 | 訊息在該玩家的送出佇列裡等待的時間 |
| `ch1_p56_dtrans` | 第 1 章 p56 | 傳輸延遲 `L / R` | `L` 是訊息位元數（再加 TCP 的 4 bytes 長度欄位或 UDP 的 8 bytes 標頭），`R` 是 `LINK_RATE_MBPS`（100 Mbps） |
| `ch1_p56_dprop` | 第 1 章 p56 | 傳播延遲 | 用 ping 與 pong 量到的 RTT 的一半 |
| `ch1_p56_dtotal` | 第 1 章 p56 | `dnodal = dproc + dqueue + dtrans + dprop` | 四項四捨五入後加總，單位 ms |
| `ch1_p60_intensity` | 第 1 章 p60，Packet queueing delay | 流量強度 `La / R` | 最近 10 秒送給該玩家的位元數除以 `R` |
| `ch1_p67_loss` | 第 1 章 p67，Packet loss | 封包遺失率 | 沒有收到 pong 的 ping 所佔的比例 |
| `ch1_p70_throughput` | 第 1 章 p70，Throughput | 平均位元率 | 最近 10 秒送給該玩家的位元數除以 10 |
| `ch3_p90_estimated_rtt` | 第 3 章 p89-90，TCP round trip time, timeout | `EstimatedRTT` | ping RTT 的指數加權平均，`alpha = 0.125` |
| `ch3_p90_dev_rtt` | 第 3 章 p90 | `DevRTT` | `abs(SampleRTT - EstimatedRTT)` 的指數加權平均，`beta = 0.25` |
| `ch3_p90_timeout` | 第 3 章 p90 | `TimeoutInterval = EstimatedRTT + 4 * DevRTT` | 用上面兩個數字算出來 |

TCP 與 UDP 模式（`ICN_config.json` 的 `ch3_p2_udp`）用到第 2 章（UDP 與 TCP 的 socket 程式設計，p114 與 p118）和第 3 章（無連線的 UDP 與連線導向的 TCP，p2 與 p3）。socket 是在 Winsock 上從頭實作，沒有用 Python 的 `socket` 模組。

`ICN_config.json` 為上面每個變數各有一個 `true` / `false` 開關，可以單獨顯示或隱藏。每位玩家的下一行會把開啟的變數畫成一排小數字，滑鼠移到數字上才浮出「變數 = 值」，例如 `ch1_p67_loss = 0.0 %`。「傳輸協定」卡片的浮動字是 `ch3_p2_udp = false (TCP)`。`ch3_p2_udp` 欄位（`false` 是 TCP，`true` 是 UDP，第 3 章 p2）決定傳輸協定。

沒有顯示的情況：網頁玩家與主辦方自己的玩家沒有 ping，所以 `dprop` 記為 0，也沒有 RTT 與遺失率。
