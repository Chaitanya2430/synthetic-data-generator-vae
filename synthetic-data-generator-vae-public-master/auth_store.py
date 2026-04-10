import json
import os
import hashlib
import binascii
from datetime import datetime

USERS_FILE = os.path.join("data", "users.json")


def _ensure_store():
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump({"users": []}, f, indent=2)


def _load_users():
    _ensure_store()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("users", [])


def _save_users(users):
    _ensure_store()
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump({"users": users}, f, indent=2)


def _hash_password(password, salt_hex=None):
    if salt_hex is None:
        salt_hex = binascii.hexlify(os.urandom(16)).decode("ascii")
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        binascii.unhexlify(salt_hex),
        120000,
    )
    return f"{salt_hex}${binascii.hexlify(dk).decode('ascii')}"


def _verify_password(password, stored):
    try:
        salt_hex, saved_hash = stored.split("$", 1)
    except ValueError:
        return False
    recalculated = _hash_password(password, salt_hex).split("$", 1)[1]
    return recalculated == saved_hash


def create_user(username, email, password, full_name=""):
    users = _load_users()
    username_l = username.strip().lower()
    email_l = email.strip().lower()

    for user in users:
        if user["username"].lower() == username_l:
            return False, "Username already exists."
        if user["email"].lower() == email_l:
            return False, "Email already exists."

    users.append(
        {
            "username": username.strip(),
            "email": email.strip(),
            "full_name": full_name.strip(),
            "password": _hash_password(password),
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
    )
    _save_users(users)
    return True, "Account created successfully."


def authenticate_user(identifier, password):
    users = _load_users()
    ident = identifier.strip().lower()

    for user in users:
        if user["username"].lower() == ident or user["email"].lower() == ident:
            return _verify_password(password, user["password"]), user

    return False, None
