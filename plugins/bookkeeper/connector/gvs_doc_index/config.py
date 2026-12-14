"""Settings. Every value has a safe default; advanced users can override a few with environment variables."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

# Default embedding model: BAAI/bge-small-en-v1.5 (MIT, 384 dimensions, 512-token context).
# Pinned to one revision and checked against known SHA-256 hashes after download.
DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
DEFAULT_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
MODEL_FILES = {
    "onnx/model.onnx": "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",  # gitleaks:allow (file hash)
}
DEFAULT_MODEL_BYTES = 133_093_490 + 711_396
# The model card asks for this prefix on short retrieval queries (documents get none).
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

DB_NAME = "library.sqlite"
CATALOG_NAME = "index.md"


def cache_root() -> Path:
    env = os.environ.get("DOC_INDEX_CACHE_DIR")
    if env:
        return Path(env).expanduser()
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = home / "Library" / "Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
    return base / "gvs-doc-index"


@dataclass(frozen=True)
class ModelConfig:
    repo: str
    revision: str
    pooling: str            # "cls" or "mean"
    query_prefix: str
    hashes: dict            # file -> sha256 ("" means not checked)
    local_dir: Path | None  # a folder that already holds onnx/model.onnx and tokenizer.json

    @property
    def name(self) -> str:
        return self.repo

    def folder(self) -> Path:
        if self.local_dir:
            return self.local_dir
        return cache_root() / "models" / self.repo.replace("/", "--") / self.revision


def model_config() -> ModelConfig:
    repo = os.environ.get("DOC_INDEX_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    default = repo == DEFAULT_MODEL
    local = os.environ.get("DOC_INDEX_MODEL_DIR")
    return ModelConfig(
        repo=repo,
        revision=os.environ.get("DOC_INDEX_MODEL_REVISION", DEFAULT_REVISION if default else "main"),
        pooling=os.environ.get("DOC_INDEX_MODEL_POOLING", "cls" if default else "mean"),
        query_prefix=os.environ.get("DOC_INDEX_QUERY_PREFIX", BGE_QUERY_PREFIX if default else ""),
        hashes=dict(MODEL_FILES) if default else {f: "" for f in MODEL_FILES},
        local_dir=Path(local).expanduser() if local else None,
    )
