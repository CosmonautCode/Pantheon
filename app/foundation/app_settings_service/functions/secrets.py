"""Secrets at rest (plan 16, decision P2). On Windows, DPAPI ties the encryption to this user on
this machine. Elsewhere a random key file in the user's home folder is used with a keyed
stream: it stops casual copying of ``app.db``, not someone with full access to the machine."""

from __future__ import annotations

import base64
import ctypes
import hashlib
import hmac
import os
import sys
from ctypes import wintypes
from pathlib import Path

__all__ = ["decrypt", "encrypt", "mask"]

_KEY_FILE = Path.home() / ".pantheon" / "secret.key"


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    crypt = ctypes.windll.crypt32  # type: ignore[attr-defined]
    buf = ctypes.create_string_buffer(data, len(data))
    blob_in, blob_out = _Blob(len(data), buf), _Blob()
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not fn(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        raise OSError("the system could not protect or read the secret")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)  # type: ignore[attr-defined]


def _file_key() -> bytes:
    if not _KEY_FILE.exists():
        _KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        _KEY_FILE.write_bytes(os.urandom(32))
    return _KEY_FILE.read_bytes()


def _stream(data: bytes, nonce: bytes) -> bytes:
    key, out, counter = _file_key(), bytearray(), 0
    while len(out) < len(data):
        out += hmac.new(key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        counter += 1
    return bytes(a ^ b for a, b in zip(data, out, strict=False))


def encrypt(text: str) -> str:
    data = text.encode("utf-8")
    if sys.platform == "win32":
        return "dpapi:" + base64.b64encode(_dpapi(data, True)).decode()
    nonce = os.urandom(16)
    return "file:" + base64.b64encode(nonce + _stream(data, nonce)).decode()


def decrypt(stored: str) -> str:
    kind, _, body = stored.partition(":")
    raw = base64.b64decode(body)
    if kind == "dpapi":
        return _dpapi(raw, False).decode("utf-8")
    return _stream(raw[16:], raw[:16]).decode("utf-8")


def mask(key: str) -> str:
    """Enough to tell keys apart, never enough to use one."""
    return f"{key[:6]}…{key[-4:]}" if len(key) > 12 else "…"
