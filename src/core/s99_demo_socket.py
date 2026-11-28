# ---- demo 同一個程式開 server thread 跟 client 互傳字串 ----
import sys
import threading
from pathlib import Path

# 把 src 加進搜尋路徑 因為直接執行這個檔案時 Python 不知道 core 套件在哪
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.s00_constants import INADDR_LOOPBACK
from core.s10_my_socket import MySocket, winsock

TAG_LOG = "[log]"       # 狀態訊息的標籤 (連線 離線 開關)
TAG_CLIENT = "[client]" # client 送出的內容的標籤
TAG_SERVER = "[server]" # server 收到的內容的標籤

print_lock = threading.Lock()  # 印字用的鎖 因為 server 跟 client 兩條 thread 共用同一個終端機
server_printed = threading.Event()  # server 印完的通知 因為 client 要等 server 印完才顯示下一個 [client] 提示


# ---- 加鎖的 print 一次只讓一條 thread 印 ----
def log(tag: str, text: str) -> None:
    with print_lock:
        print(f"{tag} {text}")


# ---- 問使用者要用哪個 port ----
def ask_port(who: str) -> int:
    while True:
        text = input(f"{TAG_LOG} {who} port: ").strip()
        if text.isdigit():
            return int(text)
        log(TAG_LOG, "請輸入數字")


# ---- 一直問 port 直到 bind 成功 回傳綁到的 port 因為 port 可能被佔用或被系統保留 ----
def bind_with_prompt(sock: MySocket, who: str) -> int:
    while True:
        port = ask_port(who)
        try:
            sock.bind(INADDR_LOOPBACK, port)
            return port
        except (OSError, ValueError) as e:
            log(TAG_LOG, f"{who} port {port} 開不起來: {e}")


# ---- server 接一個 client 收到字串就打印 ----
def run_server(srv: MySocket) -> None:
    try:
        conn, addr = srv.accept()
    except OSError:
        return  # 主 thread 關掉 srv 時 accept 會被中斷 這時直接結束
    log(TAG_LOG, f"server 接到 client {addr[0]}:{addr[1]}")
    server_printed.set()
    with conn:
        try:
            while True:
                log(TAG_SERVER, f"收到: {conn.recv_message()}")
                server_printed.set()
        except ConnectionError:
            log(TAG_LOG, f"client {addr[0]}:{addr[1]} 離線")


# ---- 一直問 client port 直到連上 server ----
# 失敗就換一個新的 socket 因為 connect 失敗後這個 socket 不能再用
# connect 也可能失敗 因為同一組 client port 跟 server port 剛斷線時會暫時停在 TIME_WAIT
def connect_with_prompt(server_port: int) -> tuple[MySocket, int]:
    while True:
        cli = MySocket()
        try:
            client_port = bind_with_prompt(cli, "client")
            cli.connect(INADDR_LOOPBACK, server_port)
            return cli, client_port
        except OSError as e:
            cli.close()
            log(TAG_LOG, f"client 連不上: {e}")
        except BaseException:
            cli.close()
            raise


# ---- client 重複讀輸入並傳給 server 空字串跳過 因為空訊息沒意義 ----
# 輸入提示用 [client] 因為使用者打的字就是 client 要送出的內容
def run_client(server_port: int) -> None:
    cli, client_port = connect_with_prompt(server_port)
    with cli:
        log(TAG_LOG, f"client {INADDR_LOOPBACK}:{client_port} 已連線 (Ctrl+C 離開)")
        while True:
            server_printed.wait()
            server_printed.clear()
            try:
                text = input(f"{TAG_CLIENT} ")
            except (KeyboardInterrupt, EOFError):
                with print_lock:
                    print()  # 先補換行再斷線 因為 server 的離線訊息要從新的一行開始
                break
            if text:
                cli.send_message(text)
            else:
                server_printed.set()  # 空字串沒送出 server 不會印 所以自己放行


# ---- bind / listen 在主 thread 做 因為 port 開不起來時要直接在這裡重問 ----
# accept 之後放 thread 因為 client 的 input() 要在主 thread 才收得到 Ctrl+C
def main() -> None:
    with winsock(), MySocket() as srv:
        try:
            port = bind_with_prompt(srv, "server")
            srv.listen()
            log(TAG_LOG, f"server listening on {INADDR_LOOPBACK}:{port}")
            server = threading.Thread(target=run_server, args=(srv,), daemon=True)
            server.start()
            run_client(port)
            server.join()  # 等 server 印完離線訊息 因為 client 關閉後 server 才會結束
        except (KeyboardInterrupt, EOFError):
            with print_lock:
                print()  # 補換行 因為 Ctrl+C 中斷 input() 時游標還停在提示後面
        log(TAG_LOG, "結束")


if __name__ == "__main__":
    main()
