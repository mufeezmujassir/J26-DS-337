"""Extend verified attraction vectors with deterministic taxonomy-node vectors.

Attraction vectors are copied byte-for-value from the verified base artifact.
Activity, category, district, and province nodes are encoded from the frozen
graph snapshot with the same normalized BGE model.  No database or Qdrant write
is possible from this command.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

from app.graph_recommendation.graph import GraphSnapshot
from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def taxonomy_document(node: Any) -> str:
    lines = [f"Tourism {node.entity_type}: {node.name.strip()}"]
    if node.description and node.description.strip():
        lines.append(f"Description: {node.description.strip()}")
    if node.entity_type == "district" and node.attributes.get("province"):
        lines.append(f"Province: {node.attributes['province']}")
    lines.append("Country: Sri Lanka")
    return "\n".join(lines)


def validate_vector(vector: list[float], *, dimension: int) -> list[float]:
    values = [float(value) for value in vector]
    if len(values) != dimension or not all(math.isfinite(value) for value in values):
        raise ValueError("Taxonomy embedding has invalid dimension or non-finite values")
    norm = math.sqrt(sum(value * value for value in values))
    if not math.isfinite(norm) or norm <= 0 or abs(norm - 1.0) > 1e-3:
        raise ValueError("Taxonomy embedding is not normalized")
    return values


def build(graph_path: Path, base_vectors_path: Path, output: Path) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty graph-feature directory")
    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    graph_digest = graph.manifest()["sha256"]
    base_manifest_path = base_vectors_path.parent / "manifest.json"
    base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
    if base_manifest.get("graph_sha256") != graph_digest:
        raise ValueError("Base semantic vectors belong to another graph")
    if base_manifest.get("semantic_vectors_sha256") != sha256(base_vectors_path.read_bytes()).hexdigest():
        raise ValueError("Base semantic-vector digest mismatch")
    model = str(base_manifest.get("embedding_model") or "")
    dimension = int(base_manifest.get("vector_dimension") or 0)
    if model != AttractionEmbeddingService.MODEL_NAME or dimension != AttractionEmbeddingService.EXPECTED_DIMENSION:
        raise ValueError("Configured embedding model/dimension differs from the verified base artifact")

    vectors = json.loads(base_vectors_path.read_text(encoding="utf-8"))
    attraction_ids = {node.id for node in graph.nodes if node.entity_type == "attraction"}
    if set(vectors) != attraction_ids:
        raise ValueError("Base vector artifact must exactly cover graph attractions")
    for identifier, vector in vectors.items():
        validate_vector(vector, dimension=dimension)

    documents = {}
    encoded_counts = Counter()
    for node in graph.nodes:
        if node.entity_type == "attraction":
            continue
        document = taxonomy_document(node)
        result = AttractionEmbeddingService.encode_document(document)
        if result.model_name != model or result.dimension != dimension:
            raise ValueError(f"Embedding contract changed while encoding {node.id}")
        vectors[node.id] = validate_vector(result.vector, dimension=dimension)
        documents[node.id] = document
        encoded_counts[node.entity_type] += 1
    if set(vectors) != set(graph.index):
        raise ValueError("Extended vectors do not exactly cover every graph node")

    vector_bytes = (json.dumps(dict(sorted(vectors.items())), indent=2, sort_keys=True,
                               allow_nan=False) + "\n").encode("utf-8")
    manifest = {
        "schema_version": "graph_semantic_vectors_v2_all_nodes",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "graph_sha256": graph_digest,
        "base_attraction_vectors_sha256": base_manifest["semantic_vectors_sha256"],
        "semantic_vectors_sha256": sha256(vector_bytes).hexdigest(),
        "taxonomy_documents_sha256": sha256(canonical_bytes(documents)).hexdigest(),
        "embedding_model": model,
        "vector_dimension": dimension,
        "node_count": len(vectors),
        "copied_attraction_vectors": len(attraction_ids),
        "encoded_taxonomy_vectors": sum(encoded_counts.values()),
        "encoded_by_type": dict(sorted(encoded_counts.items())),
        "missing_node_ids": [],
        "postgresql_writes_executed": False,
        "qdrant_writes_executed": False,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "semantic_vectors.json").write_bytes(vector_bytes)
    (output / "taxonomy_documents.json").write_text(
        json.dumps(documents, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--base-vectors", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(args.graph, args.base_vectors, args.output)
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(result, indent=2, sort_keys=True))
