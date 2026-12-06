import io
import shutil
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from env.tool_dir import TOOL_DIR
from output import terminal_log

DOWNLOAD_TIMEOUT = 120


@dataclass(frozen=True)
class Tool:
    exe: str
    url: str
    winget: str
    site: str
    zipped: bool = False


TOOLS = {
    "cloudflare": Tool(
        exe="cloudflared.exe",
        url="https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe",
        winget="winget install --id Cloudflare.cloudflared",
        site="https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/",
    ),
    "ngrok": Tool(
        exe="ngrok.exe",
        url="https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip",
        winget="winget install --id Ngrok.Ngrok",
        site="https://ngrok.com/download",
        zipped=True,
    ),
}


def find_exe(name: str) -> Path | None:
    tool = TOOLS[name]
    on_path = shutil.which(tool.exe.removesuffix(".exe"))
    if on_path:
        return Path(on_path)
    local = TOOL_DIR / tool.exe
    return local if local.exists() else None


def ensure_exe(name: str) -> Path | None:
    found = find_exe(name)
    if found:
        return found
    tool = TOOLS[name]
    if sys.platform != "win32":
        terminal_log.info("tunnel", f"{tool.exe} not found, install it from {tool.site}")
        return None
    terminal_log.info("tunnel", f"{tool.exe} not found, downloading {tool.url}")
    try:
        download(tool)
    except OSError as error:
        terminal_log.info("tunnel", f"download failed: {error}")
        terminal_log.info("tunnel", f"install manually: {tool.winget}  or from {tool.site}")
        return None
    terminal_log.info("tunnel", f"downloaded to {TOOL_DIR / tool.exe}")
    return TOOL_DIR / tool.exe


def download(tool: Tool) -> None:
    TOOL_DIR.mkdir(exist_ok=True)
    with urllib.request.urlopen(tool.url, timeout=DOWNLOAD_TIMEOUT) as response:
        data = response.read()
    if tool.zipped:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            data = archive.read(tool.exe)
    (TOOL_DIR / tool.exe).write_bytes(data)
