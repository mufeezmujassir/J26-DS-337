# Graph recommendation: human relevance review runbook

Run commands from `D:\restore\Research_2027\wandaraya-backend` in Windows Command Prompt. The Docker `fastapi-cutover` service must be running. The commands use the existing, frozen graph and Node2Vec artifacts. No command assigns relevance grades automatically.

## 1. Write the tourist queries

List the existing usable activity and category IDs:

```cmd
docker compose exec -T fastapi-cutover python -m scripts.list_graph_review_taxonomy --graph /app/artifacts/graph/2026-12-04-v1/graph.json --node2vec /app/artifacts/node2vec/2026-12-04-v1
```

Copy `data\graph_recommendation\queries.template.csv` to `data\graph_recommendation\queries.v1.csv`, then fill the new file. It has three columns:

```csv
query_id,query,preference_node_ids
```

Each row needs a unique stable query ID, a natural-language tourist request, and one or more verified taxonomy IDs separated by `|`. For example, `activity:4` is Hiking. Include any travel style or geographic preference in the query text. Use at least three distinct queries for a pipeline trial. For a research evaluation, design a substantially larger, varied query set before freezing the final packet; a three-query trial cannot support a reliable accuracy claim. Do not copy the synthetic Stage 12.2F reviewer labels.

## 2. Freeze candidate pools and reviewer packets

```cmd
docker compose exec -T fastapi-cutover python -m scripts.prepare_graph_human_review --graph /app/artifacts/graph/2026-12-04-v1/graph.json --node2vec /app/artifacts/node2vec/2026-12-04-v1 --queries /app/data/graph_recommendation/queries.v1.csv --output /app/data/graph_recommendation/review_v1
```

For each query, this selects the top ten Node2Vec attractions, the top ten from the existing Qdrant semantic search, and five reproducibly sampled background attractions. It deduplicates candidates and assigns entire queries to train/validation/test before labels are seen. The output is in `data\graph_recommendation\review_v1`:

- `reviewer_R1.csv` and `reviewer_R2.csv`: share **only** the respective file with each reviewer. They contain the same candidate universe in different random orders, with blank label fields and no model scores or ranks.
- `pool_private.json`, `sources_private.json`, and `manifest.json`: keep these private and unchanged. `sources_private.json` identifies retrieval sources and ranks.
- `attestation.template.json`: fill later, after the real review.

The output directory must not already contain files. To revise queries or candidate selection, make a new version such as `review_v2` and keep the old packet for audit.

## 3. Complete two independent reviews

Each person edits only their own CSV. For every row, fill:

- `relevance_0_to_3`: `0` irrelevant, `1` weakly relevant, `2` relevant, `3` highly relevant. Leave blank only when `cannot_judge=yes`.
- `cannot_judge`: exactly `yes` or `no`.
- `reason`: a specific explanation of at least eight characters. If the supplied metadata is insufficient or contradictory, use `cannot_judge=yes` and explain why. Reviewers may verify facts from trustworthy sources, but should not see model ranks or each other's grades.

Keep IDs, query text, attraction facts, columns, and all rows unchanged. The validator rejects missing grades, missing reasons, added/missing candidates, and changed source fields. Reviewers should not discuss grades until both files are submitted.

For the revised v3 packet, the 218 unchanged rows per reviewer were carried forward from v1 with source hashes. The only new human work is the 50 q007/q008 rows in each reviewer file. Compact blank-only forms are available at `review_v3/pending_R1.csv` and `review_v3/pending_R2.csv`. The original R1 and R2 reviewers may fill these smaller forms independently, then import only their grades, cannot-judge flags, and reasons:

```cmd
docker compose exec -T fastapi-cutover python -m scripts.pending_graph_review import --packet /app/data/graph_recommendation/review_v3
```

The importer checks that every pending row has a complete human decision and that its context hash matches the frozen packet. It preserves backups of the main reviewer CSVs. Run the `check` command below **after** import. The compact forms were generated with `python -m scripts.pending_graph_review export --packet data/graph_recommendation/review_v3` and should not be regenerated into the same folder.

## 4. Check reviews and resolve disagreements

After both reviewers return their files, run:

```cmd
docker compose exec -T fastapi-cutover python -m scripts.finalize_graph_human_review check --packet /app/data/graph_recommendation/review_v1 --graph /app/artifacts/graph/2026-12-04-v1/graph.json
```

This validates both complete files and creates `review_v1\adjudication.csv`. A third person completes every disagreement row, filling `final_relevance_0_to_3` or `final_cannot_judge=yes`, `adjudicator_id`, and a reason. If there are no disagreements, leave the header-only file as generated. Original reviewer grades are never overwritten.

Copy `attestation.template.json` to `attestation.json`. Enter three distinct person IDs for `R1`, `R2`, and `adjudicator_id`; set `human_review_confirmed` to `true` and `synthetic_labels_used` to `false` **only if those statements are true**. The adjudicator ID must match the value used in `adjudication.csv`.

## 5. Export final judgments and pairwise labels

```cmd
docker compose exec -T fastapi-cutover python -m scripts.finalize_graph_human_review export --packet /app/data/graph_recommendation/review_v1 --graph /app/artifacts/graph/2026-12-04-v1/graph.json --attestation /app/data/graph_recommendation/review_v1/attestation.json --output /app/data/graph_recommendation/labels_v1
```

The new `labels_v1` directory contains `final_judgments.csv`, `preference_pairs.json`, and `manifest.json` with source hashes and split counts. The exporter uses only judged grades 2–3 as positives and 0–1 as negatives for the **same query**. `cannot_judge` rows are excluded. It stops if any query lacks both a judged positive and a judged negative, if disagreements remain, or if a query would leak across splits. Never fill missing negatives from unvisited attractions.

Send `queries.v1.csv`, the two completed reviewer files, `adjudication.csv`, `attestation.json` (pseudonymous IDs are fine), and `labels_v1/manifest.json` for the next audit. GAT training additionally requires verified semantic vectors; the Qdrant audit found 887 points without an embedding-model marker. Keep the final test split sealed until model selection is complete.
