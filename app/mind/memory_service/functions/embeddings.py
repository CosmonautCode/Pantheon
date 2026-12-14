"""Sentence embeddings for memory text (local MiniLM, copied from HyenaBot).

Module-level state: the tokenizer and model, loaded on first use. With local models switched
off (tests, a machine without the model) a hashed bag of words stands in: worse, but the same
shape, so ranking still works.
"""

from __future__ import annotations

import hashlib
import re
import threading

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

from app.foundation.common_service import hf_models

__all__ = ["configure", "embed", "from_blob", "reset", "similarity", "to_blob"]

_model_name = "sentence-transformers/all-MiniLM-L6-v2"
_enabled = True
_tokenizer = None
_model = None
_load_lock = threading.Lock()  # turns at two places may embed at once (plan 31)
_HASH_DIM = 384
_WORD = re.compile(r"[a-z0-9']+")


def configure(model_name: str, *, enabled: bool = True) -> None:
    global _model_name, _enabled
    if model_name != _model_name or enabled != _enabled:
        reset()
    _model_name, _enabled = model_name, enabled


def reset() -> None:
    global _tokenizer, _model
    _tokenizer = None
    _model = None


def _loaded():
    global _tokenizer, _model
    with _load_lock:
        if _model is None:
            _tokenizer = hf_models.from_pretrained(AutoTokenizer.from_pretrained, _model_name)
            model = hf_models.from_pretrained(AutoModel.from_pretrained, _model_name)
            model.eval()
            _model = model
    return _tokenizer, _model


def _hashed(text: str) -> np.ndarray:
    vector = np.zeros(_HASH_DIM, dtype=np.float32)
    for word in _WORD.findall(text.lower()):
        digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
        vector[int.from_bytes(digest, "little") % _HASH_DIM] += 1.0
    return vector


def embed(text: str) -> np.ndarray:
    """Mean-pooled, L2-normalised float32 vector for ``text``. Blocking."""
    if _enabled:
        tokenizer, model = _loaded()
        encoded = tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
        with torch.no_grad():
            output = model(**encoded)
        mask = encoded["attention_mask"].unsqueeze(-1)
        pooled = (output.last_hidden_state * mask).sum(dim=1) / mask.sum(dim=1)
        vector = pooled.squeeze().cpu().numpy().astype(np.float32)
    else:
        vector = _hashed(text)
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


def to_blob(vector: np.ndarray) -> bytes:
    return np.asarray(vector, dtype=np.float32).tobytes()


def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def similarity(query: np.ndarray, blob: bytes) -> float:
    """Cosine similarity; 0 for a vector of another size."""
    vector = from_blob(blob)
    return float(np.dot(query, vector)) if vector.shape == query.shape else 0.0
