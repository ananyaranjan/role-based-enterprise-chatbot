import base64
import hashlib
import hmac
import json
import os

from .config import ROOT, load_config

_ITER = 200_000


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITER)
    return base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_b64, _ = stored.split("$")
        salt = base64.b64decode(salt_b64)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def _users_path():
    return ROOT / load_config()["paths"]["users_file"]


def load_users() -> list[dict]:
    path = _users_path()
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["users"]


def save_users(users: list[dict]) -> None:
    _users_path().write_text(json.dumps({"users": users}, indent=2), encoding="utf-8")


def authenticate(username: str, password: str) -> dict | None:
    username = username.strip().lower()
    for u in load_users():
        if u["username"].lower() == username and verify_password(password, u["password"]):
            return {"username": u["username"], "name": u["name"], "role": u["role"]}
    return None
