"""Registration and password verification."""

import hashlib
import hmac
import os


ITERATIONS = 200_000


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    )
    return f"{ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    try:
        iterations, salt_hex, digest_hex = stored_hash.split("$")
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


class Authenticator:
    def __init__(self, database):
        self.database = database

    def register(self, username, password):
        username = username.strip()
        if len(username) < 3 or len(username) > 40:
            raise ValueError("Username must be between 3 and 40 characters.")
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        self.database.create_user(username, hash_password(password))

    def login(self, username, password):
        record = self.database.get_user(username.strip())
        if record is None or not verify_password(password, record["password_hash"]):
            return None
        return {"user_id": record["user_id"], "username": record["username"]}

    def ensure_demo_user(self):
        if self.database.get_user("admin") is None:
            self.register("admin", "Admin123!")
