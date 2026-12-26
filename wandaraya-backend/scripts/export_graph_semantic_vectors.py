"""Export verified attraction vectors from Qdrant for graph-model training.

The command is deliberately read-only.  It requires exact attraction coverage,
verified embedding provenance, finite normalized vectors, and stable graph IDs
before it writes a versioned artifact directory.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

from app.graph_recommendation.graph import GraphSnapshot


EXPECTED_MODEL = "BAAI/bge-large-en-v1.5"
EXPECTED_DIMENSION = 1024
NORM_TOLERANCE = 1e-3


def _attraction_nodes(graph: GraphSnapshot) -> dict[int, str]:
    result: dict[int, str] = {}
    for node in graph.nodes:
        if node.entity_type != "attraction":
            continue
        try:
            source_id = int(node.source_id)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Attraction graph node has a non-integer source ID: {node.id}") from exc
        if source_id in result:
            raise ValueError(f"Duplicate attraction source ID in graph: {source_id}")
        result[source_id] = node.id
    if not result:
        raise ValueError("Graph contains no attraction nodes")
    return result


def _collection_dimension(client: Any, collection: str) -> int:
    info = client.get_collection(collection_name=collection)
    config = info.config.params.vectors
    if isinstance(config, dict):
        raise ValueError("Named-vector Qdrant collections are not supported by this exporter")
    size = getattr(config, "size", None)
    if not isinstance(size, int):
        raise ValueError("Qdrant collection does not expose a valid vector dimension")
    return size


def _validate_vector(raw: Any, *, dimension: int) -> tuple[list[float] | None, list[str]]:
    reasons: list[str] = []
    if raw is None or isinstance(raw, dict) or isinstance(raw, (str, bytes)):
        return None, ["missing_or_named_vector"]
    try:
        values = [float(value) for value in raw]
    except (TypeError, ValueError, OverflowError):
        return None, ["non_numeric_vector"]
    if len(values) != dimension:
        reasons.append("unexpected_dimension")
    if not all(math.isfinite(value) for value in values):
        reasons.append("non_finite_value")
    if not reasons:
        norm = math.sqrt(sum(value * value for value in values))
        if not math.isfinite(norm) or norm <= 0:
            reasons.append("invalid_norm")
        elif abs(norm - 1.0) > NORM_TOLERANCE:
            reasons.append("not_normalized")
    return values, reasons


def collect_verified_vectors(
    client: Any,
    graph: GraphSnapshot,
    *,
    collection: str,
    expected_model: str = EXPECTED_MODEL,
    expected_dimension: int = EXPECTED_DIMENSION,
    page_size: int = 256,
) -> tuple[dict[str, list[float]], dict[str, Any]]:
    """Read and validate the complete Qdrant collection without modifying it."""
    graph.validate()
    if page_size < 1 or page_size > 10_000:
        raise ValueError("page_size must be between 1 and 10000")
    actual_dimension = _collection_dimension(client, collection)
    if actual_dimension != expected_dimension:
        raise ValueError(
            f"Qdrant vector dimension is {actual_dimension}; expected {expected_dimension}"
        )

    expected = _attraction_nodes(graph)
    observed: set[int] = set()
    vectors: dict[str, list[float]] = {}
    rejected: list[dict[str, Any]] = []
    unexpected: list[int | str] = []
    offset = None

    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=page_size,
            offset=offset,
            with_payload=True,
            with_vectors=True,
        )
        for point in points:
            try:
                point_id = int(point.id)
            except (TypeError, ValueError, OverflowError):
                unexpected.append(str(point.id))
                continue
            if point_id in observed:
                rejected.append({"attraction_id": point_id, "reasons": ["duplicate_point_id"]})
                continue
            observed.add(point_id)
            if point_id not in expected:
                unexpected.append(point_id)
                continue

            payload = dict(point.payload or {})
            reasons: list[str] = []
            try:
                payload_id = int(payload.get("attraction_id"))
            except (TypeError, ValueError, OverflowError):
                payload_id = None
            if payload_id != point_id:
                reasons.append("payload_id_mismatch")
            if payload.get("embedding_model") != expected_model:
                reasons.append("embedding_model_mismatch")
            vector, vector_reasons = _validate_vector(point.vector, dimension=expected_dimension)
            reasons.extend(vector_reasons)
            if reasons:
                rejected.append({"attraction_id": point_id, "reasons": sorted(set(reasons))})
                continue
            vectors[expected[point_id]] = vector  # type: ignore[assignment]
        if offset is None:
            break

    missing = sorted(set(expected) - observed)
    diagnostics = {
        "missing_attraction_ids": missing,
        "unexpected_point_ids": sorted(unexpected, key=str),
        "rejected_points": sorted(rejected, key=lambda item: str(item["attraction_id"])),
    }
    if missing or unexpected or rejected or len(vectors) != len(expected):
        raise ValueError(
            "Semantic vector export validation failed: "
            f"expected={len(expected)}, valid={len(vectors)}, missing={len(missing)}, "
            f"unexpected={len(unexpected)}, rejected={len(rejected)}; "
            f"diagnostics={json.dumps(diagnostics, sort_keys=True)}"
        )
    return dict(sorted(vectors.items())), diagnostics


def export_vectors(
    client: Any,
    graph: GraphSnapshot,
    *,
    collection: str,
    output: Path,
    qdrant_url: str,
    expected_model: str = EXPECTED_MODEL,
    expected_dimension: int = EXPECTED_DIMENSION,
) -> dict[str, Any]:
    """Validate first, then atomically create the two training artifacts."""
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty, versioned output directory")
    vectors, diagnostics = collect_verified_vectors(
        client,
        graph,
        collection=collection,
        expected_model=expected_model,
        expected_dimension=expected_dimension,
    )

    vector_bytes = (
        json.dumps(vectors, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")
    vector_digest = sha256(vector_bytes).hexdigest()
    manifest = {
        "schema_version": "graph_semantic_vectors_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "graph_sha256": graph.manifest()["sha256"],
        "semantic_vectors_sha256": vector_digest,
        "embedding_model": expected_model,
        "vector_dimension": expected_dimension,
        "collection": collection,
        "qdrant_url": qdrant_url,
        "point_count": len(vectors),
        **diagnostics,
        "postgresql_writes_executed": False,
        "qdrant_writes_executed": False,
    }
    manifest_bytes = (
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")

    output.mkdir(parents=True, exist_ok=True)
    vector_path = output / "semantic_vectors.json"
    manifest_path = output / "manifest.json"
    vector_temp = output / ".semantic_vectors.json.tmp"
    manifest_temp = output / ".manifest.json.tmp"
    try:
        vector_temp.write_bytes(vector_bytes)
        manifest_temp.write_bytes(manifest_bytes)
        vector_temp.replace(vector_path)
        manifest_temp.replace(manifest_path)
    finally:
        vector_temp.unlink(missing_ok=True)
        manifest_temp.unlink(missing_ok=True)
    return manifest


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("--graph", type=Path, required=True)
    value.add_argument("--qdrant-url", required=True)
    value.add_argument("--collection", required=True)
    value.add_argument("--output", type=Path, required=True)
    return value


def main() -> None:
    args = parser().parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    from qdrant_client import QdrantClient

    client = QdrantClient(url=args.qdrant_url)
    manifest = export_vectors(
        client,
        graph,
        collection=args.collection,
        output=args.output,
        qdrant_url=args.qdrant_url,
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
