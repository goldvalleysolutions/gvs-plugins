"""Local embeddings with an ONNX model, downloaded once into a user cache and then used offline.

The model is never part of the plugin package. The first time it is needed, the files are fetched
from Hugging Face in a background thread (about 127 MB for the default model) and checked against
pinned SHA-256 hashes. A folder that already holds the files can be named with DOC_INDEX_MODEL_DIR
for computers that cannot reach Hugging Face.
"""
from __future__ import annotations

import hashlib
import os
import threading
import urllib.request
from pathlib import Path
from typing import Protocol

import numpy as np

from .config import ModelConfig, model_config

HF = os.environ.get("DOC_INDEX_HF_ENDPOINT", "https://huggingface.co").rstrip("/")


class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...


class OnnxEmbedder:
    def __init__(self, cfg: ModelConfig):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder = cfg.folder()
        self.name, self.cfg = cfg.name, cfg
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tok.enable_truncation(max_length=512)
        self.tok.enable_padding()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1))
        self.sess = ort.InferenceSession(str(folder / "onnx" / "model.onnx"), opts, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.dim = int(self.sess.get_outputs()[0].shape[-1])

    def _run(self, texts: list[str]) -> np.ndarray:
        out = []
        for i in range(0, len(texts), 16):
            enc = self.tok.encode_batch(texts[i:i + 16])
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            hidden = self.sess.run(None, feed)[0]
            if self.cfg.pooling == "mean":
                m = mask[..., None].astype(np.float32)
                vec = (hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None)
            else:
                vec = hidden[:, 0]
            vec = vec / np.clip(np.linalg.norm(vec, axis=1, keepdims=True), 1e-12, None)
            out.append(vec.astype(np.float32))
        return np.vstack(out) if out else np.zeros((0, self.dim), dtype=np.float32)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._run(texts)

    def embed_query(self, text: str) -> np.ndarray:
        return self._run([self.cfg.query_prefix + text])[0]


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class ModelManager:
    """Owns the model files and the loaded embedder. States: missing, downloading, ready, error."""

    def __init__(self, cfg: ModelConfig | None = None, embedder: Embedder | None = None):
        self.cfg = cfg or model_config()
        self._embedder = embedder
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self.error: str | None = None
        self.done_bytes = 0

    @property
    def name(self) -> str:
        return self._embedder.name if self._embedder else self.cfg.name

    def files_present(self) -> bool:
        f = self.cfg.folder()
        return all((f / rel).is_file() for rel in self.cfg.hashes)

    def state(self) -> str:
        if self._embedder is not None or self.files_present() and not self.downloading():
            return "ready"
        if self.downloading():
            return "downloading"
        return "error" if self.error else "missing"

    def downloading(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def status(self) -> dict:
        st = {"model": self.name, "state": self.state()}
        if st["state"] == "downloading":
            st["downloaded_mb"] = round(self.done_bytes / 1e6, 1)
        if st["state"] == "error":
            st["error"] = self.error
        if st["state"] in ("missing", "downloading", "error") and not self.cfg.local_dir:
            st["download_size_mb"] = 127 if self.cfg.hashes and all(self.cfg.hashes.values()) else None
        return st

    def start_download(self) -> None:
        with self._lock:
            if self._embedder is not None or self.files_present() or self.downloading() or self.cfg.local_dir:
                return
            self.error = None
            self._thread = threading.Thread(target=self._download, name="model-download", daemon=True)
            self._thread.start()

    def _download(self) -> None:
        folder = self.cfg.folder()
        try:
            for rel, sha in self.cfg.hashes.items():
                dest = folder / rel
                if dest.is_file():
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(dest.suffix + ".part")
                url = f"{HF}/{self.cfg.repo}/resolve/{self.cfg.revision}/{rel}"
                h = hashlib.sha256()
                with urllib.request.urlopen(url, timeout=60) as r, tmp.open("wb") as fh:
                    for block in iter(lambda: r.read(1 << 20), b""):
                        fh.write(block)
                        h.update(block)
                        self.done_bytes += len(block)
                if sha and h.hexdigest() != sha:
                    tmp.unlink(missing_ok=True)
                    raise RuntimeError(f"{rel} did not match its expected checksum; it was not used")
                tmp.replace(dest)
        except Exception as exc:  # network blocked, disk full, checksum
            self.error = (f"The search model could not be downloaded ({exc}). Check the internet connection, "
                          "or place the model files in a folder and set DOC_INDEX_MODEL_DIR to it.")

    def embedder(self, wait: float = 0.0) -> Embedder | None:
        """The loaded embedder, or None while it is not available yet."""
        if self._embedder is not None:
            return self._embedder
        self.start_download()
        if self._thread:
            self._thread.join(timeout=wait)
        if self.state() != "ready":
            return None
        with self._lock:
            if self._embedder is None:
                if self.cfg.local_dir is None:
                    for rel, sha in self.cfg.hashes.items():
                        if sha and _sha256(self.cfg.folder() / rel) != sha:
                            self.error = f"The cached model file {rel} is damaged; delete it and try again."
                            return None
                self._embedder = OnnxEmbedder(self.cfg)
        return self._embedder
