"""Embedding providers, disk cache and area-embedding storage.

This module adds an optional semantic layer. It does not change scoring yet.
numpy and sentence-transformers are imported lazily/optionally so the module
remains importable when those packages are unavailable.
"""

from __future__ import annotations

import hashlib
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .utils import resolve_module_path

LOGGER = logging.getLogger(__name__)

FAKE_MODEL_NAME = "fake-hashed-bow-dim64"
FAKE_DIM = 64
VALID_KINDS = ("query", "passage")


def require_numpy() -> Any:
    """Import and return numpy, raising a clear error when it is unavailable."""
    try:
        import numpy as np
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ImportError(
            "numpy is required for semantic embeddings. Install it with 'pip install numpy'. "
            "Do not edit requirements files for this project."
        ) from exc
    return np


def text_hash(text: str) -> str:
    """Return sha256 hex digest of a text (used for staleness checks)."""
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def l2_normalise(vectors: Any, np: Any = None) -> Any:
    """L2-normalise a 1-D or 2-D array along its last/row axis."""
    np = np or require_numpy()
    arr = np.asarray(vectors, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.ndim != 2:
        raise ValueError(f"Expected a 1-D or 2-D array, got shape {arr.shape}")
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    safe_norms = np.where(norms <= 0.0, 1.0, norms)
    return (arr / safe_norms).astype(np.float32)


class EmbeddingProvider(ABC):
    """Abstract text embedding provider.

    Implementations return L2-normalised vectors with shape ``(n_texts, dim)``.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider/model name used for cache keys and metadata."""

    @property
    @abstractmethod
    def dim(self) -> int:
        """Return the embedding dimension."""

    @abstractmethod
    def embed(self, texts: Sequence[str], kind: str = "query") -> Any:
        """Embed texts as ``query`` or ``passage`` and return L2-normalised vectors."""


class FakeEmbeddingProvider(EmbeddingProvider):
    """Deterministic hashed bag-of-words provider for offline tests.

    Each token is hashed into one of ``dim`` buckets with a deterministic sign.
    Vectors are L2-normalised. The ``kind`` argument is accepted for interface
    compatibility but does not alter fake embeddings.
    """

    def __init__(self, dim: int = FAKE_DIM, model_name: str = FAKE_MODEL_NAME) -> None:
        if dim <= 0:
            raise ValueError("dim must be positive")
        self._dim = int(dim)
        self._model_name = str(model_name)

    @property
    def name(self) -> str:
        """Return the fake provider name."""
        return self._model_name

    @property
    def dim(self) -> int:
        """Return the fake embedding dimension."""
        return self._dim

    def embed(self, texts: Sequence[str], kind: str = "query") -> Any:
        """Return deterministic L2-normalised hashed bag-of-words vectors."""
        if kind not in VALID_KINDS:
            raise ValueError(f"Unknown embedding kind '{kind}'. Expected one of {VALID_KINDS}")
        np = require_numpy()
        if isinstance(texts, str):
            texts = [texts]
        items = list(texts)
        matrix = np.zeros((len(items), self._dim), dtype=np.float32)
        for row, text in enumerate(items):
            for raw_token in str(text).lower().split():
                token = raw_token.strip(".,;:!?\"'()[]{}")
                if not token:
                    continue
                digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
                bucket = int.from_bytes(digest[:4], "big") % self._dim
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                matrix[row, bucket] += sign
        return l2_normalise(matrix, np)


class SentenceTransformerProvider(EmbeddingProvider):
    """Sentence-transformer provider with lazy model loading and disk caching.

    Model name and query/passage prefixes come from config. e5-style models
    typically need ``query: `` and ``passage: `` prefixes.
    """

    def __init__(
        self,
        model_name: str,
        query_prefix: str = "",
        passage_prefix: str = "",
        cache_dir: Optional[str | Path] = None,
    ) -> None:
        self.model_name = str(model_name)
        self.query_prefix = str(query_prefix or "")
        self.passage_prefix = str(passage_prefix or "")
        self.cache = EmbeddingCache(cache_dir) if cache_dir is not None else None
        self._model: Any = None
        self._dim: Optional[int] = None

    @property
    def name(self) -> str:
        """Return the configured model name."""
        return self.model_name

    @property
    def dim(self) -> int:
        """Return the model's embedding dimension (loads the model if needed)."""
        if self._dim is None:
            model = self._load_model()
            dimension = int(model.get_sentence_embedding_dimension())
            if dimension <= 0:
                raise RuntimeError(f"Embedding model '{self.model_name}' reported an invalid dimension")
            self._dim = dimension
        return self._dim

    def _load_model(self) -> Any:
        """Import sentence-transformers and load the configured model lazily."""
        if self._model is not None:
            return self._model
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except ImportError as exc:
            raise ImportError(
                "sentence-transformers is required for SentenceTransformerProvider. "
                "Install it with 'pip install sentence-transformers'. "
                "Do not edit requirements files for this project."
            ) from exc
        try:
            self._model = SentenceTransformer(self.model_name)
        except Exception as exc:
            raise RuntimeError(
                f"Could not load embedding model '{self.model_name}'. "
                f"Check the model name and local availability: {exc}"
            ) from exc
        LOGGER.info("Loaded embedding model '%s'", self.model_name)
        return self._model

    def embed(self, texts: Sequence[str], kind: str = "query") -> Any:
        """Embed prefixed texts, using the disk cache when available."""
        if kind not in VALID_KINDS:
            raise ValueError(f"Unknown embedding kind '{kind}'. Expected one of {VALID_KINDS}")
        np = require_numpy()
        if isinstance(texts, str):
            texts = [texts]
        items = [str(text) for text in texts]
        if not items:
            return np.zeros((0, self.dim), dtype=np.float32)

        prefix = self.query_prefix if kind == "query" else self.passage_prefix
        prefixed = [prefix + text for text in items]

        cached: Dict[int, Any] = {}
        missing_indices: List[int] = []
        if self.cache is not None:
            for index, text in enumerate(prefixed):
                hit = self.cache.get(self.name, text)
                if hit is not None:
                    cached[index] = hit
                else:
                    missing_indices.append(index)
        else:
            missing_indices = list(range(len(prefixed)))

        if missing_indices:
            model = self._load_model()
            raw = model.encode(
                [prefixed[i] for i in missing_indices],
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            fresh = l2_normalise(raw, np)
            for position, index in enumerate(missing_indices):
                vector = np.asarray(fresh[position], dtype=np.float32)
                cached[index] = vector
                if self.cache is not None:
                    self.cache.set(self.name, prefixed[index], vector)

        result = np.stack([np.asarray(cached[i], dtype=np.float32) for i in range(len(items))])
        return l2_normalise(result, np)


class EmbeddingCache:
    """Disk cache keyed by (model name, sha256 of the final embedded text)."""

    def __init__(self, cache_dir: Optional[str | Path] = None) -> None:
        raw = Path(cache_dir) if cache_dir else resolve_module_path("data/embedding_cache")
        self.cache_dir = raw if raw.is_absolute() else resolve_module_path(str(raw))
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, model_name: str, text: str) -> Path:
        key = hashlib.sha256(f"{model_name}\0{text}".encode("utf-8")).hexdigest()
        return self.cache_dir / f"{key}.npy"

    def get(self, model_name: str, text: str) -> Optional[Any]:
        """Return a cached vector or None when absent/unreadable."""
        np = require_numpy()
        path = self._path(model_name, text)
        if not path.exists():
            return None
        try:
            return np.load(path, allow_pickle=False)
        except Exception as exc:  # pragma: no cover - defensive
            LOGGER.warning("Ignoring unreadable embedding cache file %s: %s", path, exc)
            return None

    def set(self, model_name: str, text: str, vector: Any) -> Path:
        """Store a vector in the cache and return the file path."""
        np = require_numpy()
        path = self._path(model_name, text)
        np.save(path, np.asarray(vector, dtype=np.float32), allow_pickle=False)
        return path


class AreaEmbeddingStore:
    """Load per-area embeddings and detect stale text hashes."""

    def __init__(
        self,
        embeddings_path: Optional[str | Path] = None,
        meta_path: Optional[str | Path] = None,
    ) -> None:
        defaults = {
            "embeddings": "data/area_embeddings.npz",
            "meta": "data/embedding_meta.json",
        }
        self.embeddings_path = self._resolve(embeddings_path, defaults["embeddings"])
        self.meta_path = self._resolve(meta_path, defaults["meta"])
        self.area_ids: List[str] = []
        self.vectors: Any = None
        self.meta: Dict[str, Any] = {}
        self._by_id: Dict[str, int] = {}
        self._load()

    @staticmethod
    def _resolve(value: Optional[str | Path], default: str) -> Path:
        raw = Path(value) if value else Path(default)
        return raw if raw.is_absolute() else resolve_module_path(str(raw))

    def _load(self) -> None:
        """Load npz vectors and metadata when both files exist."""
        np = require_numpy()
        if not self.embeddings_path.exists() or not self.meta_path.exists():
            LOGGER.info("Area embeddings not found; store is empty")
            return
        try:
            with np.load(self.embeddings_path, allow_pickle=False) as data:
                self.area_ids = [str(value) for value in data["area_ids"].tolist()]
                self.vectors = np.asarray(data["vectors"], dtype=np.float32)
            self.meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except Exception as exc:
            LOGGER.warning("Could not load area embeddings/meta: %s", exc)
            self.area_ids = []
            self.vectors = None
            self.meta = {}
            return
        if self.vectors is not None and self.vectors.shape[0] != len(self.area_ids):
            LOGGER.warning("Area embedding count mismatch; treating store as empty")
            self.area_ids = []
            self.vectors = None
            return
        self._by_id = {area_id: index for index, area_id in enumerate(self.area_ids)}
        LOGGER.info("Loaded %s area embeddings (model=%s)", len(self.area_ids), self.model)

    @property
    def model(self) -> str:
        """Return the model name recorded in metadata."""
        return str(self.meta.get("model", ""))

    @property
    def dim(self) -> Optional[int]:
        """Return the recorded embedding dimension."""
        value = self.meta.get("dim")
        return int(value) if value is not None else None

    @property
    def built_at(self) -> Optional[str]:
        """Return the recorded build timestamp."""
        value = self.meta.get("built_at")
        return str(value) if value is not None else None

    def get(self, area_id: str) -> Optional[Any]:
        """Return the vector for an area, or None when it is missing."""
        if self.vectors is None:
            return None
        index = self._by_id.get(str(area_id))
        if index is None:
            return None
        require_numpy()
        return self.vectors[index].copy()

    def stale_entries(self, descriptions: Dict[str, str]) -> List[str]:
        """Return area ids whose description hash changed or that are missing."""
        recorded: Dict[str, str] = dict(self.meta.get("text_hashes") or {})
        stale: List[str] = []
        for area_id, description in descriptions.items():
            expected = text_hash(description)
            if area_id not in self._by_id or recorded.get(area_id) != expected:
                stale.append(area_id)
        return sorted(stale)


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def minmax_normalise(values: Sequence[float]) -> List[float]:
    """Min-max normalise values to 0..1; constant inputs map to 0.5."""
    items = [float(v) for v in values]
    if not items:
        return []
    lo = min(items)
    hi = max(items)
    if hi - lo <= 1e-12:
        return [0.5 for _ in items]
    return [(v - lo) / (hi - lo) for v in items]


def compute_semantic_scores(
    query_vectors: Any,
    area_ids: Sequence[str],
    area_matrix: Any,
    aggregation: str = "mean",
    normalisation: str = "minmax",
) -> Dict[str, float]:
    """Compute per-area semantic scores from query/area embeddings.

    Args:
        query_vectors: L2-normalised query vectors, shape (n_queries, dim).
        area_ids: Area IDs aligned to rows of `area_matrix`.
        area_matrix: L2-normalised area vectors, shape (n_areas, dim).
        aggregation: How to aggregate across query phrases (`mean` or `max`).
        normalisation: Output normalisation (`minmax` or `none`).

    Returns:
        Mapping of area_id to semantic score in 0..1 (or raw cosine when none).
    """
    np = require_numpy()
    q = np.asarray(query_vectors, dtype=np.float32)
    a = np.asarray(area_matrix, dtype=np.float32)
    ids = [str(x) for x in area_ids]
    if q.ndim == 1:
        q = q.reshape(1, -1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    if a.shape[0] != len(ids):
        raise ValueError("area_ids and area_matrix row count must match")
    if q.size == 0 or a.size == 0 or len(ids) == 0:
        return {area_id: 0.0 for area_id in ids}
    if q.shape[1] != a.shape[1]:
        raise ValueError(
            f"Embedding dimension mismatch: queries dim={q.shape[1]} areas dim={a.shape[1]}"
        )

    # Cosine similarity for L2-normalised vectors is dot product.
    sims = q @ a.T  # (n_queries, n_areas)
    if aggregation == "max":
        raw = np.max(sims, axis=0)
    else:
        # default mean
        raw = np.mean(sims, axis=0)
    raw_list = [float(x) for x in raw.tolist()]

    if normalisation == "none":
        scores = [float(clamp_like(x)) for x in raw_list]
    else:
        scores = minmax_normalise(raw_list)
    return {area_id: float(scores[i]) for i, area_id in enumerate(ids)}


def clamp_like(value: float) -> float:
    """Clamp a float to [0, 1] for score outputs."""
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return float(value)

