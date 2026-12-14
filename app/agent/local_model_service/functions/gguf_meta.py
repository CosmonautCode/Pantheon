"""Read the header of a GGUF model file: the facts the fit estimate needs (plan 28, D4).

GGUF: magic ``GGUF``, a uint32 version, uint64 tensor and key counts, then key/value pairs.
Only the header is read, never the weights. Reading stops once the wanted keys are found.
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any, BinaryIO

__all__ = ["kv_kb_per_token", "read"]

_SCALARS = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?",
            10: "<Q", 11: "<q", 12: "<d"}  # fmt: skip
_STRING, _ARRAY = 8, 9
_WANTED = ("block_count", "context_length", "embedding_length", "attention.head_count",
           "attention.head_count_kv", "attention.key_length", "attention.value_length",
           "expert_count", "expert_used_count")  # fmt: skip
MAX_KEYS = 4096


def _string(f: BinaryIO) -> str:
    (n,) = struct.unpack("<Q", f.read(8))
    return f.read(n).decode("utf-8", "replace")


def _value(f: BinaryIO, kind: int) -> Any:
    if kind in _SCALARS:
        fmt = _SCALARS[kind]
        return struct.unpack(fmt, f.read(struct.calcsize(fmt)))[0]
    if kind == _STRING:
        return _string(f)
    if kind == _ARRAY:
        inner, n = struct.unpack("<IQ", f.read(12))
        if inner in _SCALARS:  # skip a long array of numbers without reading each one
            f.seek(struct.calcsize(_SCALARS[inner]) * n, 1)
            return None
        return [_value(f, inner) for _ in range(n)] if n <= 16 else [_skip(f, inner, n)]
    raise ValueError(f"unknown GGUF value type {kind}")


def _skip(f: BinaryIO, inner: int, n: int) -> None:
    for _ in range(n):
        _value(f, inner)


def read(path: Path) -> dict[str, Any]:
    """``architecture``, ``file_size`` and the wanted ``<arch>.*`` keys without their prefix.
    Raises ``ValueError`` for a file that is not GGUF."""
    found: dict[str, Any] = {"file_size": path.stat().st_size}
    with path.open("rb") as f:
        if f.read(4) != b"GGUF":
            raise ValueError(f"{path.name} is not a GGUF file")
        version, _tensors, keys = struct.unpack("<IQQ", f.read(20))
        if version < 2:
            raise ValueError(f"{path.name} uses GGUF version {version}, which is too old")
        for _ in range(min(keys, MAX_KEYS)):
            key = _string(f)
            (kind,) = struct.unpack("<I", f.read(4))
            value = _value(f, kind)
            if key == "general.architecture":
                found["architecture"] = value
            elif key == "general.name":
                found["name"] = value
            arch = found.get("architecture")
            if arch and key.startswith(f"{arch}.") and key[len(arch) + 1 :] in _WANTED:
                found[key[len(arch) + 1 :]] = value
            if key.startswith("tokenizer."):
                break  # the model keys come before the tokenizer's
    return found


def kv_kb_per_token(meta: dict[str, Any]) -> float | None:
    """KV cache per token at q8_0, in KB, for a plain transformer. None if a key is missing."""
    layers, heads_kv = meta.get("block_count"), meta.get("attention.head_count_kv")
    key_len = meta.get("attention.key_length")
    if key_len is None and meta.get("embedding_length") and meta.get("attention.head_count"):
        key_len = meta["embedding_length"] // meta["attention.head_count"]
    if not (layers and heads_kv and key_len):
        return None
    value_len = meta.get("attention.value_length") or key_len
    return layers * heads_kv * (key_len + value_len) / 1024
