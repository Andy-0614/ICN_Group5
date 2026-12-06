import hashlib
import secrets

from env.dotenv import append_env, read_env

TOKEN_KEY = "server_token"


def load_token() -> str:
    token = read_env().get(TOKEN_KEY)
    if token:
        return token
    token = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
    append_env(TOKEN_KEY, token)
    return token
