"""
Password hashing and session tokens for Civora.

Sessions live in a `sessions` table that is created by db.py on startup.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta


PBKDF2_ITERATIONS = 200_000
SESSION_DAYS = 30


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if not stored or not password:
        return False
    if "$" in stored:
        salt_hex, hash_hex = stored.split("$", 1)
        try:
            salt = bytes.fromhex(salt_hex)
        except ValueError:
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(dk.hex(), hash_hex)
    # Legacy plaintext (migration only)
    return hmac.compare_digest(stored, password)


def create_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    session_id = secrets.token_hex(16)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    expires = (datetime.now() + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO sessions (id, user_id, token, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
        (session_id, user_id, token, now, expires),
    )
    return token


def validate_session(conn, token: str):
    if not token:
        return None
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = conn.execute(
        "SELECT user_id FROM sessions WHERE token = ? AND expires_at > ?",
        (token, now),
    ).fetchone()
    if not row:
        return None
    return conn.execute("SELECT * FROM users WHERE user_id = ?", (row["user_id"],)).fetchone()


def invalidate_session(conn, token: str) -> bool:
    if not token:
        return False
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    return True
