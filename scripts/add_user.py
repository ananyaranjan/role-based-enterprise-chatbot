"""Add or update a user:  python scripts/add_user.py"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.auth import hash_password, load_users, save_users  # noqa: E402
from src.config import load_config  # noqa: E402

cfg = load_config()
print("Roles available:", ", ".join(cfg["roles"]))
username = input("Username: ").strip().lower()
name = input("Full name: ").strip()
role = input("Role: ").strip().lower()
if role not in cfg["roles"]:
    sys.exit("Unknown role. Add it under 'roles' in config.yaml first.")
pw = getpass.getpass("Password: ")

users = [u for u in load_users() if u["username"] != username]
users.append({"username": username, "name": name, "role": role, "password": hash_password(pw)})
save_users(users)
print(f"Saved {username} ({role}).")
