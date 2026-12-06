"""Small one-time data fixes, applied automatically at start-up. Safe to run repeatedly."""
from .auth import hash_password, load_users, save_users, verify_password
from .config import base_roles, delete_override, override_roles, save_overrides

# (username, old display name, new display name)
RENAMES = [("kabir", "Kabir Singh", "Kabir Sharma")]


def run() -> None:
    users, changed = load_users(), False
    for u in users:
        for username, old, new in RENAMES:
            if u["username"] == username and u["name"] == old:
                u["name"] = new
                changed = True

    # The baseline role "employee" was renamed "intern".
    if "employee" not in base_roles():
        ov = override_roles()
        if "employee" in ov:  # access changes saved from the admin screen
            lst = ov["employee"]
            delete_override("employee")
            if "intern" not in ov:
                save_overrides({"intern": lst})
        for u in users:
            if u["role"] == "employee":
                u["role"] = "intern"
                changed = True
                if verify_password("employee@123", u["password"]):  # still the demo password
                    u["password"] = hash_password("intern@123")
    if changed:
        save_users(users)
