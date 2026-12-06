import json
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OVERRIDES = ROOT / "access_overrides.json"


def _load_env() -> None:
    """Reads KEY=value lines from .env in the project root (no extra package needed)."""
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_groq_key() -> str:
    _load_env()
    return os.environ.get("GROQ_API_KEY", "").strip()


def load_config() -> dict:
    """config.yaml, plus any role->department changes saved from the admin screen."""
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if OVERRIDES.exists():
        try:
            cfg["roles"].update(json.loads(OVERRIDES.read_text(encoding="utf-8"))["roles"])
        except Exception:
            pass
    return cfg


def base_roles() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["roles"]


def override_roles() -> dict:
    if OVERRIDES.exists():
        try:
            return json.loads(OVERRIDES.read_text(encoding="utf-8")).get("roles", {})
        except Exception:
            return {}
    return {}


def delete_override(role: str) -> None:
    cur = override_roles()
    cur.pop(role, None)
    OVERRIDES.write_text(json.dumps({"roles": cur}, indent=2), encoding="utf-8")


def save_overrides(roles: dict) -> None:
    cur = {}
    if OVERRIDES.exists():
        try:
            cur = json.loads(OVERRIDES.read_text(encoding="utf-8")).get("roles", {})
        except Exception:
            cur = {}
    cur.update(roles)
    OVERRIDES.write_text(json.dumps({"roles": cur}, indent=2), encoding="utf-8")


def data_path(cfg) -> Path:
    p = ROOT / cfg["paths"]["data_dir"]
    p.mkdir(exist_ok=True)
    return p


def discover_departments(cfg) -> list[str]:
    return sorted(p.name for p in data_path(cfg).iterdir() if p.is_dir())


def allowed_departments(cfg, role: str) -> list[str]:
    wanted = cfg["roles"].get(role, [])
    existing = discover_departments(cfg)
    if "*" in wanted:
        return existing
    return [d for d in wanted if d in existing]
