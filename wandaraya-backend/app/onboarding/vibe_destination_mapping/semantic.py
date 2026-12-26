from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .embeddings import (
    AreaEmbeddingStore,
    FakeEmbeddingProvider,
    SentenceTransformerProvider,
    compute_semantic_scores,
)
from .utils import resolve_module_path

LOGGER = logging.getLogger(__name__)


@dataclass
class SemanticPrepareResult:
    """Prepared semantic matching data for a scoring pass."""

    active: bool = False
    scores_by_area_id: Dict[str, float] = field(default_factory=dict)
    best_phrase_by_area_id: Dict[str, str] = field(default_factory=dict)
    assumptions: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    model_name: str = ""


class SemanticMatcher:
    """Lazy semantic matcher using area embeddings and vibe phrases.

    Provider and store are created once on first use and cached on the instance.
    """

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        self.config = config or {}
        self._provider: Any = None
        self._store: AreaEmbeddingStore | None = None
        self._provider_ready: bool = False
        self._store_ready: bool = False

    def _semantic_cfg(self) -> Dict[str, Any]:
        return dict((self.config.get("semantic") or {}))

    def is_enabled(self) -> bool:
        return bool(self._semantic_cfg().get("enabled", False))

    def _get_provider(self) -> Any:
        if self._provider_ready:
            return self._provider
        self._provider_ready = True
        cfg = self._semantic_cfg()
        provider_name = str(cfg.get("provider", "sentence_transformer"))
        if provider_name == "fake":
            self._provider = FakeEmbeddingProvider()
        else:
            self._provider = SentenceTransformerProvider(
                model_name=str(cfg.get("model_name", "intfloat/multilingual-e5-small")),
                query_prefix=str(cfg.get("query_prefix", "query: ")),
                passage_prefix=str(cfg.get("passage_prefix", "passage: ")),
                cache_dir=cfg.get("embedding_cache_dir", "data/embedding_cache"),
            )
        return self._provider

    def _get_store(self) -> AreaEmbeddingStore:
        if self._store_ready and self._store is not None:
            return self._store
        cfg = self._semantic_cfg()
        self._store = AreaEmbeddingStore(
            embeddings_path=cfg.get("embeddings_path", "data/area_embeddings.npz"),
            meta_path=cfg.get("embedding_meta_path", "data/embedding_meta.json"),
        )
        self._store_ready = True
        return self._store

    def prepare(
        self,
        profile: Any,
        candidates: Sequence[Any],
    ) -> SemanticPrepareResult:
        """Prepare semantic scores for candidate destinations.

        Returns a neutral result when semantic is disabled or unavailable.
        """
        cfg = self._semantic_cfg()
        if not bool(cfg.get("enabled", False)):
            return SemanticPrepareResult(active=False)

        phrases = [str(p).strip() for p in (getattr(profile, "vibe_phrases", None) or []) if str(p).strip()]
        if not phrases:
            return SemanticPrepareResult(
                active=False,
                notes=["Semantic scoring enabled but no vibe_phrases provided; semantic_match not used."],
            )

        try:
            provider = self._get_provider()
            store = self._get_store()
        except Exception as exc:
            LOGGER.warning("Semantic components unavailable; falling back to tags-only: %s", exc)
            return SemanticPrepareResult(
                active=False,
                notes=[f"Semantic scoring unavailable ({exc}); fell back to tags-only scoring."],
            )

        # Model/dimension mismatch => do not use semantic.
        store_model = str(getattr(store, "model", "") or "")
        provider_model = str(getattr(provider, "name", "") or "")
        if store_model and provider_model and store_model != provider_model:
            return SemanticPrepareResult(
                active=False,
                notes=[
                    f"Semantic store model '{store_model}' does not match provider '{provider_model}'; fell back to tags-only scoring."
                ],
            )

        store_dim = getattr(store, "dim", None)
        provider_dim = getattr(provider, "dim", None)
        if store_dim is not None and provider_dim is not None and int(store_dim) != int(provider_dim):
            return SemanticPrepareResult(
                active=False,
                notes=[
                    f"Semantic embedding dimension mismatch (store={store_dim}, provider={provider_dim}); fell back to tags-only scoring."
                ],
            )

        # Collect embeddings.
        present_ids: List[str] = []
        present_vectors: List[Any] = []
        missing_ids: List[str] = []
        candidate_ids: List[str] = []
        for dest in candidates:
            area_id = str(getattr(dest, "area_id"))
            candidate_ids.append(area_id)
            vector = store.get(area_id)
            if vector is None:
                missing_ids.append(area_id)
                continue
            present_ids.append(area_id)
            present_vectors.append(vector)

        if not present_ids:
            return SemanticPrepareResult(
                active=False,
                notes=["Semantic scoring enabled but no area embeddings were available; semantic_match not used."],
            )

        try:
            import numpy as np

            query_vectors = provider.embed(phrases, kind="query")
            area_matrix = np.stack([np.asarray(v, dtype=np.float32) for v in present_vectors])
            # Raw scores for present areas only.
            raw_scores = compute_semantic_scores(
                query_vectors=query_vectors,
                area_ids=present_ids,
                area_matrix=area_matrix,
                aggregation=str(cfg.get("phrase_aggregation", "mean")),
                normalisation=str(cfg.get("normalisation", "minmax")),
            )
            best_phrases = self._best_phrases(
                phrases=phrases,
                query_vectors=np.asarray(query_vectors, dtype=np.float32),
                area_ids=present_ids,
                area_matrix=area_matrix,
            )
        except Exception as exc:
            LOGGER.warning("Semantic scoring failed; falling back to tags-only: %s", exc)
            return SemanticPrepareResult(
                active=False,
                notes=[f"Semantic scoring unavailable ({exc}); fell back to tags-only scoring."],
            )

        # All candidate areas get a score when semantic is active:
        # min-max normalised across areas with embeddings, missing areas get neutral 0.5.
        scores: Dict[str, float] = {area_id: float(raw_scores.get(area_id, 0.5)) for area_id in candidate_ids}
        for area_id in missing_ids:
            scores[area_id] = 0.5

        assumptions: List[str] = []
        if missing_ids:
            assumptions.append(
                f"{len(missing_ids)} area(s) missing embeddings; semantic_match set to neutral 0.5 for them."
            )

        return SemanticPrepareResult(
            active=True,
            scores_by_area_id=scores,
            best_phrase_by_area_id=best_phrases,
            assumptions=assumptions,
            notes=[],
            model_name=provider_model,
        )

    @staticmethod
    def _best_phrases(
        phrases: List[str],
        query_vectors: Any,
        area_ids: List[str],
        area_matrix: Any,
    ) -> Dict[str, str]:
        """Return the best-matching query phrase per area."""
        try:
            import numpy as np

            q = np.asarray(query_vectors, dtype=np.float32)
            a = np.asarray(area_matrix, dtype=np.float32)
            if q.ndim == 1:
                q = q.reshape(1, -1)
            if a.ndim == 1:
                a = a.reshape(1, -1)
            if not phrases or q.size == 0 or a.size == 0:
                return {}
            sims = q @ a.T  # (n_queries, n_areas)
            best_idx = np.argmax(sims, axis=0)
            out: Dict[str, str] = {}
            for i, area_id in enumerate(area_ids):
                j = int(best_idx[i])
                if 0 <= j < len(phrases):
                    out[str(area_id)] = phrases[j]
            return out
        except Exception:
            return {}
