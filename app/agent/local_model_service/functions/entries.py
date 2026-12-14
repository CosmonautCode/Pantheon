"""Build an installed model's entry: from the catalog, or from a GGUF file's header for any
other model (plan 28, D2)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.agent.local_model_service.functions import catalog, gguf_meta
from app.agent.local_model_service.functions import library as models

__all__ = ["BYTES_PER_PARAM", "DEFAULT_CONTEXT", "from_catalog", "from_file"]

GB = 1024**3
BYTES_PER_PARAM = 0.6  # about Q4_K_M
DEFAULT_CONTEXT = 16384
_FIT_KEYS = ("name", "note", "size", "sha256", "params_b", "active_b", "layers", "moe",
             "kv_kb_per_token", "context", "thinking", "keeps_prompt", "quality",
             "licence")  # fmt: skip


def from_catalog(model_id: str, path: Path) -> dict[str, Any]:
    known = catalog.entry(model_id) or {}
    return {"id": model_id, "file": path.name, "source": known.get("url"), "catalog": True,
            **{k: known[k] for k in _FIT_KEYS if k in known}}  # fmt: skip


def from_file(path: Path, source: str | None, *, keep_path: bool) -> dict[str, Any]:
    """Any GGUF file. Raises ``ValueError`` for a file that is not GGUF."""
    meta = gguf_meta.read(path)
    params = meta["file_size"] / GB / BYTES_PER_PARAM
    experts, used = meta.get("expert_count") or 0, meta.get("expert_used_count") or 0
    active = params * used / experts if experts and used else params
    model_id = models.slug(path.name)
    if catalog.entry(model_id):
        model_id = f"{model_id}-file"
    return {
        "id": model_id, "name": meta.get("name") or path.stem,
        "note": f"Added by you ({meta.get('architecture', 'unknown')}).",
        "file": str(path) if keep_path else path.name, "source": source, "catalog": False,
        "size": meta["file_size"], "params_b": round(params, 1), "active_b": round(active, 1),
        "layers": meta.get("block_count") or 32, "moe": bool(experts),
        "kv_kb_per_token": gguf_meta.kv_kb_per_token(meta) or 64,
        "context": min(int(meta.get("context_length") or DEFAULT_CONTEXT), DEFAULT_CONTEXT),
        "thinking": False, "quality": "Unknown", "licence": "See the model's page",
    }  # fmt: skip
