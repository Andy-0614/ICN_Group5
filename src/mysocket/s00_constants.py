import ctypes

# ---- 型別 ----
SOCKET = ctypes.c_size_t

# ---- 通用 ----
SUCCESS = 0 # 成功的時候 回覆 0
INVALID_SOCKET = SOCKET(-1).value # 無效socket的時候 回覆 (無號-1) = 0xFFFFFFFFFF
BITS_PER_BYTE = 8 # 8 bit = 1 byte 
NULL_TERMINATOR = 1          # 字串結尾的 '\0' 等於 1 byte

# ---- 版本 ----
WINSOCK_MAJOR = 2 # 主版本
WINSOCK_MINOR = 2 # 次版本
# 00000010 00000010
WINSOCK_VERSION = (WINSOCK_MINOR << BITS_PER_BYTE) | WINSOCK_MAJOR

# ---- 字串長度上限 ----
WSADESCRIPTION_LEN = 256    
WSASYS_STATUS_LEN = 128  

# ---- s02 socket() ----
AF_INET = 2                  # 要用哪種地址 (2 代表使用 IPv4)
SOCK_STREAM = 1              # 要用哪種傳法 (1 代表使用串流)
IPPROTO_TCP = 6              # 要用哪種協定 (6 代表使用 TCP)
SOCK_DGRAM = 2               # 要用哪種傳法 (2 代表使用資料報 UDP)
IPPROTO_UDP = 17             # 要用哪種協定 (17 代表使用 UDP)
SOCKET_ERROR = -1            # 大部分 function 失敗的時候 回覆 -1
SD_BOTH = 2                  # shutdown 要停哪一邊 (2 代表收跟送都停)

# ---- s03 port 跟 IP ----
USHORT_MAX = 0xFFFF          # port 是 16 bit (最大 65535)
PORT_MIN = 0                 # port 最小值
PORT_MAX = USHORT_MAX        # port 最大值
IPV4_ADDR_LEN = 4            # IPv4 地址長度 (4 bytes)
INET_ADDRSTRLEN = 22         # IP 轉成文字需要的空間 (22 bytes 含結尾的 '\0')
INET_PTON_SUCCESS = 1        # inet_pton 成功的時候 回覆 1
INET_PTON_INVALID = 0        # inet_pton IP 格式錯的時候 回覆 0
TEXT_ENCODING = "ascii"      # IP 字串的編碼 (ascii)

# ---- s04 sockaddr_in ----
SIN_ZERO_LEN = 8             # sockaddr_in 結尾補 0 的長度 (8 bytes)
INADDR_ANY = "0.0.0.0"       # 綁定的 IP (0.0.0.0 代表所有網卡)
INADDR_LOOPBACK = "127.0.0.1"  # 綁定的 IP (127.0.0.1 代表本機)

# ---- s05 setsockopt() ----
SOL_SOCKET = 0xFFFF          # 要改哪一層的設定 (0xFFFF 代表 socket 本身)
SO_REUSEADDR = 4             # 要改哪個設定 (4 代表 允許多個 socket bind 到同一個 port)
SO_EXCLUSIVEADDRUSE = ~SO_REUSEADDR  # 要改哪個設定 (~4 代表 這個 port 只給一個 socket bind 因為微軟建議 server 用這個)
OPTION_ON = 1                # setsockopt 要填的值 (1 代表 啟用上面選的設定)
OPTION_OFF = 0               # setsockopt 要填的值 (0 代表 停用上面選的設定)

# ---- s06 listen() ----
SOMAXCONN = 0x7FFFFFFF       # 最多排隊幾個連線 (0x7FFFFFFF 代表交給系統決定)

# ---- s09 send() / recv() ----
NO_FLAGS = 0                 # send / recv 的 flag (0 代表沒有特別要求)
RECV_CLOSED = 0              # recv 回覆 0 的時候 代表對方關閉連線
RECV_BUFFER_SIZE = 4096      # 一次 recv 最多收幾個 bytes
LENGTH_PREFIX_SIZE = 4       # 訊息前面的長度欄位 (4 bytes)
NETWORK_BYTE_ORDER = "big"   # 網路的位元組順序 (big 代表高位先送)
MAX_MESSAGE_SIZE = 1 << 20   # 一則訊息最大 (1 MiB)
MESSAGE_ENCODING = "utf-8"   # 訊息內容的編碼 (utf-8)

# ---- s13 UDP sendto() / recvfrom() ----
SO_RCVTIMEO = 0x1006         # 要改哪個設定 (0x1006 代表 recv 最多等幾 ms)
MAX_DATAGRAM_SIZE = 65507    # 一個 UDP 資料報最大的內容 (65535 - 8 UDP 標頭 - 20 IP 標頭)
UDP_HEADER_SIZE = 8          # UDP 標頭 (8 bytes)
