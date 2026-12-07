from __future__ import annotations
"""安全工具：JWT / bcrypt / AES / HMAC"""
import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Optional

from Crypto.Cipher import AES
from jose import jwt
from passlib.context import CryptContext

from .config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------- 密码 ----------
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    if not hashed:
        return False
    return pwd_context.verify(plain, hashed)


# ---------- JWT ----------
def create_access_token(data: dict[str, Any], expires_minutes: Optional[int] = None) -> str:
    to_encode = data.copy()
    expire = time.time() + (expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES) * 60
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])


# ---------- HMAC(手机号哈希，用于唯一性与登录检索) ----------
def phone_hash(phone: str) -> str:
    return hmac.new(
        settings.HMAC_SECRET.encode(), phone.encode(), hashlib.sha256
    ).hexdigest()


# ---------- AES(手机号可逆加密存储) ----------
def _pad(s: bytes) -> bytes:
    bs = AES.block_size
    return s + (bs - len(s) % bs) * bytes([bs - len(s) % bs])


def _unpad(s: bytes) -> bytes:
    return s[: -s[-1]]


def aes_encrypt(plain: str) -> str:
    if not plain:
        return ""
    key = settings.AES_KEY.encode()
    iv = os.urandom(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    ct = cipher.encrypt(_pad(plain.encode("utf-8")))
    return base64.b64encode(iv + ct).decode("utf-8")


def aes_decrypt(cipher_b64: str) -> str:
    if not cipher_b64:
        return ""
    raw = base64.b64decode(cipher_b64)
    iv, ct = raw[:16], raw[16:]
    cipher = AES.new(settings.AES_KEY.encode(), AES.MODE_CBC, iv)
    return _unpad(cipher.decrypt(ct)).decode("utf-8")


# ---------- 通用工具 ----------
def gen_order_no() -> str:
    return f"ORD{time.strftime('%Y%m%d%H%M%S')}{os.urandom(3).hex()}"


def gen_session_no() -> str:
    return f"SE{time.strftime('%Y%m%d%H%M%S')}{os.urandom(3).hex()}"


def gen_report_no() -> str:
    return f"RP{time.strftime('%Y%m%d%H%M%S')}{os.urandom(3).hex()}"
