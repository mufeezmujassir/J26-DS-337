"""Build per-area embeddings for the Vibe-to-Destination mapper.

Reads generic area descriptions from the path configured under ``semantic``,
embeds them as ``passage`` texts and writes an ``.npz`` vector file plus a
JSON metadata file. Descriptions come from seed draft data for now and can be
replaced later by rows derived from the destination_profile table.

Usage (offline, deterministic):
    python scripts/build_area_embeddings.py --provider fake

sentence-transformers is only imported when ``--provider sentence_transformer``
is used, and a clear error is raised when the package or model is unavailable.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.embeddings import (  # noqa: E402
    FakeEmbeddingProvider,
    SentenceTransformerProvider,
    text_hash,
    utc_now_iso,
)
from app.onboarding.vibe_destination_mapping.repository import SeedProfileRepository  # noqa: E402
from app.onboarding.vibe_destination_mapping.utils import (  # noqa: E402
    configure_logging,
    load_config,
    resolve_module_path,
)

LOGGER = logging.getLogger(__name__)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build area embeddings for vibe-to-destination mapping")
    parser.add_argument("--config", default=None, help="Optional path to config.yaml")
    parser.add_argument(
        "--provider",
        choices=("fake", "sentence_transformer"),
        default=None,
        help="Embedding provider (default: semantic.provider from config)",
    )
    parser.add_argument("--descriptions", default=None, help="Override descriptions JSON path")
    parser.add_argument("--out", default=None, help="Override embeddings .npz output path")
    parser.add_argument("--meta", default=None, help="Override metadata JSON output path")
    return parser.parse_args()


def _resolve(path_value: Optional[str], fallback: str) -> Path:
    return resolve_module_path(path_value or fallback)


def main() -> None:
    args = _parse_args()
    config: Dict[str, Any] = load_config(args.config)
    configure_logging(config)
    semantic = config.get("semantic", {}) or {}

    descriptions_path = _resolve(
        args.descriptions, str(semantic.get("descriptions_path", "data/seed_area_descriptions.json"))
    )
    embeddings_path = _resolve(
        args.out, str(semantic.get("embeddings_path", "data/area_embeddings.npz"))
    )
    meta_path = _resolve(
        args.meta, str(semantic.get("embedding_meta_path", "data/embedding_meta.json"))
    )

    if not descriptions_path.exists():
        raise FileNotFoundError(f"Area descriptions file not found: {descriptions_path}")

    payload = json.loads(descriptions_path.read_text(encoding="utf-8"))
    descriptions = payload.get("descriptions")
    if not isinstance(descriptions, dict) or not descriptions:
        raise ValueError(f"Descriptions file must contain a non-empty 'descriptions' object: {descriptions_path}")
    descriptions = {str(area_id): str(text) for area_id, text in descriptions.items()}

    source = str(payload.get("source", "unknown"))
    if "seed" in source.lower():
        print("SEED DATA - NOT FINAL EVIDENCE")
        print(f"WARNING: descriptions source is '{source}'. Embeddings are development-only.")

    provider_name = args.provider or str(semantic.get("provider", "sentence_transformer"))
    cache_dir = _resolve(
        str(semantic.get("embedding_cache_dir", "data/embedding_cache")), "data/embedding_cache"
    )
    if provider_name == "fake":
        provider = FakeEmbeddingProvider()
    else:
        provider = SentenceTransformerProvider(
            model_name=str(semantic.get("model_name", "intfloat/multilingual-e5-small")),
            query_prefix=str(semantic.get("query_prefix", "query: ")),
            passage_prefix=str(semantic.get("passage_prefix", "passage: ")),
            cache_dir=cache_dir,
        )

    repo = SeedProfileRepository(config=config)
    repo_ids = {profile.area_id for profile in repo.get_all()}
    description_ids = set(descriptions)
    missing = sorted(repo_ids - description_ids)
    extra = sorted(description_ids - repo_ids)
    if missing:
        LOGGER.warning("Missing descriptions for %s seed area(s): %s", len(missing), missing)
    if extra:
        LOGGER.warning("Descriptions for %s non-seed area(s): %s", len(extra), extra)

    area_ids = sorted(descriptions)
    texts = [descriptions[area_id] for area_id in area_ids]
    LOGGER.info("Embedding %s area descriptions with provider=%s", len(area_ids), provider.name)
    vectors = provider.embed(texts, kind="passage")

    import numpy as np  # lazy import

    embeddings_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        embeddings_path,
        area_ids=np.asarray(area_ids, dtype=str),
        vectors=np.asarray(vectors, dtype=np.float32),
    )

    meta = {
        "model": provider.name,
        "dim": int(provider.dim),
        "built_at": utc_now_iso(),
        "provider": provider_name,
        "source": source,
        "descriptions_path": str(descriptions_path),
        "area_count": len(area_ids),
        "text_hashes": {area_id: text_hash(descriptions[area_id]) for area_id in area_ids},
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Wrote embeddings: {embeddings_path} ({len(area_ids)} areas, dim={meta['dim']})")
    print(f"Wrote metadata:   {meta_path}")


if __name__ == "__main__":
    main()
