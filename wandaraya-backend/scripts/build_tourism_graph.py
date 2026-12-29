"""Export a versioned, read-only tourism graph from the configured database."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from app.database import AsyncSessionLocal
from app.graph_recommendation.repository import build_from_database


async def run(output: Path) -> None:
    async with AsyncSessionLocal() as db:
        # Repeatable-read keeps the six source-table reads on one DB snapshot.
        await db.connection(execution_options={"isolation_level": "REPEATABLE READ", "postgresql_readonly": True})
        graph = await build_from_database(db)
        manifest = graph.save(output)
    print(json.dumps({"output": str(output), **manifest}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(run(args.output))
