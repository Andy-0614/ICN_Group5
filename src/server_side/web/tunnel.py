import atexit
import os
import re
import subprocess
import threading

from env.dotenv import append_env, read_env
from output import terminal_log
from server_side.web.tunnel_tools import TOOLS, ensure_exe

URL_WAIT_SECONDS = 30
PUBLIC_URL_KEY = "public_url"
SECRET_KEYS = ("NGROK_AUTHTOKEN", "TUNNEL_TOKEN")
ENV_KEYS = (PUBLIC_URL_KEY, "NGROK_AUTHTOKEN", "NGROK_DOMAIN", "TUNNEL_TOKEN")
ERROR_LINES = 3
QUICK_URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
NGROK_URL = re.compile(r'"url":"(https://[^"]+)"')


def public_url() -> str:
    return read_env().get(PUBLIC_URL_KEY, "").rstrip("/")


def start_tunnel(name: str, port: int) -> str | None:
    if name not in TOOLS:
        terminal_log.info("tunnel", f"unsupported {name}, use {' / '.join(TOOLS)}")
        return None
    add_missing_keys()
    env = read_env()
    command = build_command(name, port, env)
    if command is None:
        return None
    exe = ensure_exe(name)
    if exe is None:
        return None
    process = subprocess.Popen([str(exe), *command], env=os.environ | secrets(env), text=True,
                               encoding="utf-8", errors="replace",
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    atexit.register(process.terminate)
    fixed = public_url()
    if fixed:
        threading.Thread(target=drain, args=(process,), daemon=True).start()
        return fixed
    return wait_for_url(process, QUICK_URL if name == "cloudflare" else NGROK_URL)


def build_command(name: str, port: int, env: dict[str, str]) -> list[str] | None:
    local = f"http://localhost:{port}"
    if name == "cloudflare":
        if env.get("TUNNEL_TOKEN"):
            if not public_url():
                terminal_log.info("tunnel", "with TUNNEL_TOKEN, set public_url in .env to the hostname configured in Cloudflare")
                return None
            return ["tunnel", "--no-autoupdate", "run"]
        return ["tunnel", "--no-autoupdate", "--url", local]
    if not env.get("NGROK_AUTHTOKEN"):
        terminal_log.info("tunnel", "NGROK_AUTHTOKEN in .env is empty, using the token saved by ngrok itself")
        terminal_log.info("tunnel", "no token yet? copy one from https://dashboard.ngrok.com/get-started/your-authtoken into .env")
    command = ["http", str(port), "--log", "stdout", "--log-format", "json"]
    domain = env.get("NGROK_DOMAIN")
    return command + ["--url", f"https://{domain}"] if domain else command


def add_missing_keys() -> None:
    env = read_env()
    for key in ENV_KEYS:
        if key not in env:
            append_env(key, "")


def secrets(env: dict[str, str]) -> dict[str, str]:
    return {key: env[key] for key in SECRET_KEYS if env.get(key)}


def wait_for_url(process: subprocess.Popen, pattern: re.Pattern) -> str | None:
    found: list[str] = []
    recent: list[str] = []
    ready = threading.Event()

    def read() -> None:
        for line in process.stdout:
            if line.strip():
                recent[:] = (recent + [line.strip()])[-ERROR_LINES:]
            match = pattern.search(line)
            if match and not found:
                found.append(match.group(match.lastindex or 0))
                ready.set()
        ready.set()

    threading.Thread(target=read, daemon=True).start()
    ready.wait(URL_WAIT_SECONDS)
    if not found:
        for line in recent:
            terminal_log.info("tunnel", line)
        terminal_log.info("tunnel", "tunnel reported no URL, check the errors above, the token or the network")
        process.terminate()
        return None
    return found[0]


def drain(process: subprocess.Popen) -> None:
    for _ in process.stdout:
        pass
