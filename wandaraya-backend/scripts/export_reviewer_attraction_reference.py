"""Export a read-only, reviewer-safe factual reference for frozen attractions."""
from __future__ import annotations

import argparse
import asyncio
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from sqlalchemy import text

from app.database import engine
from app.graph_recommendation.graph import GraphSnapshot


COLUMNS = (
    "attraction_id", "name", "slug", "description", "district", "province", "city",
    "address", "latitude", "longitude", "categories", "activities", "activity_details_json",
    "price_level", "phone_number", "website_url", "opening_hours_json", "vibe_tags_json",
    "experience_tags_json", "best_visit_months_json", "poya_sensitivity",
    "enriched_descriptions_json", "public_images_json",
)


def encoded(value):
    return "" if value is None else json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def public_row(row):
    return {
        "attraction_id": row["attraction_id"], "name": row["name"] or "",
        "slug": row["slug"] or "", "description": row["description"] or "",
        "district": row["district"] or "", "province": row["province"] or "",
        "city": row["city"] or "", "address": row["address"] or "",
        "latitude": row["latitude"] if row["latitude"] is not None else "",
        "longitude": row["longitude"] if row["longitude"] is not None else "",
        "categories": " | ".join(row["categories"] or []),
        "activities": " | ".join(row["activities"] or []),
        "activity_details_json": encoded(row["activity_details"]),
        "price_level": row["price_level"] if row["price_level"] is not None else "",
        "phone_number": row["phone_number"] or "", "website_url": row["website_url"] or "",
        "opening_hours_json": encoded(row["opening_hours"]),
        "vibe_tags_json": encoded(row["vibe_tags"]),
        "experience_tags_json": encoded(row["experience_tags"]),
        "best_visit_months_json": encoded(row["best_visit_months"]),
        "poya_sensitivity": row["poya_sensitivity"] or "",
        "enriched_descriptions_json": encoded(row["enriched_descriptions"]),
        "public_images_json": encoded(row["public_images"]),
    }


async def fetch(graph):
    ids = sorted(int(node.source_id) for node in graph.nodes if node.entity_type == "attraction")
    query = text("""
        SELECT a.id attraction_id, a.name, a.slug, a.description, d.name district, d.province,
               a.city, a.address, a.latitude, a.longitude, a.price_level, a.phone_number,
               a.website_url, a.opening_hours, a.vibe_tags, a.experience_tags,
               a.best_visit_months, a.poya_sensitivity,
          COALESCE((SELECT jsonb_agg(c.name ORDER BY c.name) FROM attraction_categories ac
                    JOIN categories c ON c.id=ac.category_id
                    WHERE ac.attraction_id=a.id AND c.is_active IS TRUE),'[]') categories,
          COALESCE((SELECT jsonb_agg(x.name ORDER BY x.name) FROM attraction_activities aa
                    JOIN activities x ON x.id=aa.activity_id
                    WHERE aa.attraction_id=a.id AND x.is_active IS TRUE
                      AND aa.is_available IS TRUE),'[]') activities,
          COALESCE((SELECT jsonb_agg(jsonb_build_object(
                    'activity',x.name,'duration_minutes',aa.duration_minutes,'min_age',aa.min_age,
                    'difficulty_level',aa.difficulty_level,'is_available',aa.is_available) ORDER BY x.name)
                    FROM attraction_activities aa JOIN activities x ON x.id=aa.activity_id
                    WHERE aa.attraction_id=a.id AND x.is_active IS TRUE),'[]') activity_details,
          COALESCE((SELECT jsonb_agg(jsonb_build_object(
                    'title',ad.title,'description',ad.description,'source_url',ad.source_url,
                    'language',ad.language) ORDER BY ad.id) FROM attraction_descriptions ad
                    WHERE ad.attraction_id=a.id AND ad.is_active IS TRUE),'[]') enriched_descriptions,
          COALESCE((SELECT jsonb_agg(jsonb_build_object(
                    'original_url',ai.original_url,'attribution',ai.attribution,
                    'is_primary',ai.is_primary,'mime_type',ai.mime_type,
                    'width',ai.width,'height',ai.height) ORDER BY ai.is_primary DESC,ai.id)
                    FROM attraction_images ai WHERE ai.attraction_id=a.id
                    AND ai.is_active IS TRUE AND ai.original_url IS NOT NULL),'[]') public_images
        FROM attractions a LEFT JOIN districts d ON d.id=a.district_id
        WHERE a.is_active IS TRUE AND a.id=ANY(:ids) ORDER BY a.id
    """)
    async with engine.connect() as connection:
        await connection.execute(text("BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        try:
            rows = [dict(row) for row in (await connection.execute(query, {"ids": ids})).mappings()]
        finally:
            await connection.rollback()
    returned = [int(row["attraction_id"]) for row in rows]
    if returned != ids:
        raise ValueError("Reviewer reference does not exactly cover frozen graph attractions")
    return rows


async def export(graph_path, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty output directory")
    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    rows = [public_row(row) for row in await fetch(graph)]
    output.mkdir(parents=True, exist_ok=True)
    csv_path, json_path = output / "attractions.csv", output / "attractions.json"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    json_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    manifest = {
        "schema_version": "reviewer_attraction_reference_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "graph_sha256": graph.manifest()["sha256"], "attraction_count": len(rows),
        "columns": list(COLUMNS),
        "csv_sha256": sha256(csv_path.read_bytes()).hexdigest(),
        "json_sha256": sha256(json_path.read_bytes()).hexdigest(),
        "excluded_to_reduce_bias_or_protect_data": [
            "model scores and retrieval ranks", "split assignments", "raw user reviews",
            "rating and review_count", "internal storage keys", "reviewer decisions"],
        "postgresql_transaction": "repeatable_read_read_only",
        "postgresql_writes_executed": False, "qdrant_accessed": False,
    }
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph",type=Path,required=True); parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    try: result=asyncio.run(export(args.graph,args.output))
    except (FileExistsError,ValueError) as exc: raise SystemExit(str(exc)) from exc
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__": main()
