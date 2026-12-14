# Tourism graph recommendation: implementation and research record

## Gate 0: repository findings

- The source entity for a destination is `attractions.id`. The same integer is the Qdrant point ID and `payload.attraction_id` in the existing `sri_lanka_attractions` collection. Do not create a second destination namespace.
- The existing embedding service uses `BAAI/bge-large-en-v1.5`, 1024 dimensions, with normalized vectors. Both model and dimension are environment configurable. The configured staging Qdrant collection has a single anonymous 1024-dimensional cosine vector. A live audit found 169 points marked with this embedding model and 887 points with no model marker. The latter cannot be asserted to share a verified model version without further source evidence or re-embedding.
- Existing category and activity entities and joins are `categories`, `activities`, `attraction_categories`, and `attraction_activities`. The graph builder uses these directly. `districts.province` provides a verified province label.
- `app.recommendation.content_based` supplies the semantic baseline and hard-filter behavior. `app.recommendation.unified_context` has the experimental context reranker. Its `RankingCandidate` accepts normalized semantic relevance and context evidence; a future fusion adapter should feed calibrated semantic–graph relevance there, subject to the existing production ranking guard.
- Human relevance validation exists in `app.recommendation.evaluation.human_relevance`; that alone does not establish a training set with provenance and query-disjoint splits. The Stage 12.2F reviewer CSV explicitly describes its rows as synthetic consensus labels. Stage 12.4G's component audit states that human judgments are absent. The Stage 12.3D.4 review files require provenance confirmation before reuse. No preference labels are manufactured here.
- `app.agents.recommendation_graph` is a LangGraph orchestration workflow, not a tourism knowledge graph.
- The host Python environment has no installed backend packages. The running FastAPI container has SQLAlchemy 2.0.42, Torch 2.8.0+cu128, and working PyG/torch-cluster for Node2Vec. PostgreSQL and Qdrant were inspected through the container. Node2Vec training ran; held-out recommendation evaluation has not.
- The root `requirements.txt` conflicts with the FastAPI container requirements on SQLAlchemy and NumPy. Use the FastAPI requirements file for this image. The pinned graph extension is specific to Torch 2.8.0+cu128; revise it if the Torch build changes.

## Implemented gates

| Gate | Status | Evidence and remaining requirement |
| --- | --- | --- |
| 0 repository inspection | PARTIAL | Code schema, API, retrieval, evaluation, deployment and live source inventory inspected. A usable genuine pairwise training set remains unverified. |
| 1 graph construction | PASS | Read-only PostgreSQL export produced a versioned graph and quality report. Determinism and contract tests pass. |
| 2 features | PARTIAL | Stable tensor ordering, dimension and finite-value checks, explicit missing-vector mask implemented. Qdrant ID coverage audit passes; 887 vector model markers are missing. Frozen vector export and actual tensor run remain. |
| 3 Node2Vec | PARTIAL | Trained on the real graph with PyG, verified checkpoint and normalized embeddings, and ran a structural retrieval sanity check. Held-out relevance evaluation and controlled projection comparisons remain. |
| 4 preference dataset | PARTIAL | Strict real-label pair contract and query split leakage guard implemented. Actual adjudicated labels and cold-start protocol remain. |
| 5–7 GAT and ranking | PARTIAL | Independent and Node2Vec-conditioned GAT, BPR head, full-batch training, early stopping and artifact export implemented. No runtime training, checkpoint reload test, calibrated scores, or comparison yet. |
| 8–10 fusion, evaluation, deployment | BLOCKED | No validated models, score calibration, live data, or research comparison yet. Existing semantic and context services were not changed. |

## Reproducible offline workflow

1. Install the backend database dependencies in an environment matching the deployed SQLAlchemy 2 configuration. Set the existing `DATABASE_URL` safely.
2. Export a real graph from a read-only repeatable-read transaction:

   ```sh
   python -m scripts.build_tourism_graph --output artifacts/graph/<version>
   ```

   The output directory must be empty. Preserve `manifest.json`, `graph.json`, `node_index.json`, and `quality.json` together. The digest excludes export wall time, so unchanged source rows produce identical manifests.
3. Inspect actual counts and connected destination coverage in `quality.json`. Resolve source anomalies; do not silently discard isolated attractions.
4. Export or generate frozen 1024-dimensional semantic vectors keyed by stable IDs (`attraction:<id>`, etc.). Verify actual Qdrant point payload IDs and the model version. `build_features` checks dimensions and finite values, normalizes vectors, marks missing values, and supplies `edge_index`, `edge_type`, `node_type`, and `destination_mask`. For non-attraction entities, either encode verified names/descriptions with the same frozen model or explicitly retain their missing-vector bit.
5. The FastAPI requirements pin PyG and `torch-cluster`. For a fresh image, rebuild and verify them with:

   ```sh
   docker compose --profile cutover build fastapi-cutover
   docker compose --profile cutover up -d --no-deps fastapi-cutover
   docker compose exec -T fastapi-cutover python -c "import torch, torch_geometric, torch_cluster, importlib.metadata as m; print(torch.__version__, torch_geometric.__version__, m.version('torch-cluster'))"
   ```

   These commands rebuild and restart the currently running cutover API service. For Torch 2.8, use the documented wheel matrix if the base Torch build changes. Biased Node2Vec walks (`p` or `q` other than 1) require the compatible `torch-cluster` random-walk operator. Then run:

   ```sh
   python -m scripts.train_tourism_node2vec --graph artifacts/graph/<version>/graph.json --output artifacts/node2vec/<version>
   ```

   Isolated nodes are excluded from walks and receive a zero structural vector. `trained_node_indices.json` records which rows were actually learned; serve isolated attractions through the semantic fallback.

   Validate the saved rows and inspect an exploratory taxonomy query:

   ```sh
   python -m scripts.validate_tourism_node2vec --graph artifacts/graph/<version>/graph.json --artifacts artifacts/node2vec/<version>
   python -m scripts.query_tourism_node2vec --graph artifacts/graph/<version>/graph.json --artifacts artifacts/node2vec/<version> --interest Hiking --limit 10
   ```

6. Follow `docs/graph_human_review.md` to freeze queries, produce two blinded reviewer packets, adjudicate disagreements, and export `preference_pairs.json` with query-disjoint train/validation/test groups. `validate_pairs` deliberately rejects synthetic labels for supervised claims. Train independent GAT and hybrid GAT with the **same** objective, features, splits, and tuning budget to isolate the Node2Vec contribution. `train_tourism_gat` takes `--graph`, `--vectors`, `--labels`, and `--output`; the hybrid run additionally takes `--node2vec`, `--node2vec-index`, and `--node2vec-metrics`. Test loss is sealed by default; use `--evaluate-test` only for the final selected configuration. Test the saved model after reloading.
7. Compare semantic baseline, verified rule graph, Node2Vec, independent GAT, hybrid GAT, calibrated fusion, and full context reranking on the same judged candidate universe. Report missing judgments and actual denominator definitions. Introduce graph fusion behind a separate feature flag only after calibration and failure-path tests.

The graph snapshot preserves directed relation types. The `homogeneous_projection` is explicitly symmetric and unweighted for ordinary Node2Vec and GAT; those models do not inherently learn edge semantics. No geographic `NEAR_TO` edges are invented. The first model input uses degree as a structural feature; for link-prediction experiments, compute features and Node2Vec walks **after** held-out edges are removed.

## Actual source audit, 2026-12-04

The read-only export is in `artifacts/graph/2026-12-04-v1`. Its graph SHA-256 is `0a180c2660612626269723721df056da751ca402469fc0567c6259e866667882`. The source contains 1,111 nodes (1,056 attractions, 13 activities, 8 categories, 25 districts, 9 provinces) and 4,249 edges (2,112 activity, 1,056 category, 1,056 district, 25 province). All 1,056 attractions are connected. Three taxonomy nodes are isolated. One connected component has 1,108 nodes. The largest activity hub has degree 478, so the unweighted Node2Vec projection risks overrepresenting broad activities. These are graph counts, not recommendation quality metrics.

`qdrant_audit.json` records 1,056 Qdrant staging points, exact attraction ID coverage, no payload/point ID mismatches, and a 1024-dimensional cosine vector. The 887 missing model markers are a blocking provenance gap for a fully verified semantic feature set. The audit did not read vector values. Rebuild or verify those vectors before supervised GAT experiments.

## Actual Node2Vec run, 2026-12-04

The real graph was trained on CPU for 30 epochs using the default 128-dimensional configuration (`p=q=1`). Training loss fell from 8.7655 to 1.0123 and remained finite. The saved matrix has 1,111 rows by 128 columns; 1,108 connected nodes are L2 normalized, three isolated taxonomy nodes have zero rows, and the matrix matches the checkpoint weights. A `Hiking` structural query returned ten attractions directly linked to the verified Hiking activity among its top ten. This is an exploratory sanity check, **not** independent recommendation accuracy, because the same graph edges informed both training and the direct-match check. No held-out human relevance metrics are available yet.

## Human review in progress, 2026-12-05

`data/graph_recommendation/review_v1` contains 11 frozen queries and 268 candidate rows per reviewer, split by query as 8 train, 2 validation, and 1 test. Both completed reviewer CSVs passed coverage and grade validation after 33 encoding-damaged **description** fields in each were restored from the frozen pool. Backups preserve the reviewer-submitted CSVs; no grades, cannot-judge values, or reasons were changed by that repair. The checker created `adjudication.csv` with 117 disagreements, including 39 that cross the relevant/irrelevant threshold (grades 1 versus 2). All 117 adjudication fields are now filled and pass the script's decision checks. Export remains blocked by class balance: q007 has 24 judged positives, zero negatives, and one cannot-judge; q008 has 25 judged positives and zero negatives. No final judgments or training pairs have been exported. Obtain new human judgments on additional candidates or revise those broad queries in a new frozen review version; do not manufacture negatives.

The user revised q007 and q008 in `queries.v2.csv`. A copied `review_v2` directory retained the v1 pool, so it did not represent those revised questions. A fresh `review_v3` packet was generated from the revised query file. Its pool digest differs from v1. The 218 unchanged query/attraction rows per reviewer were carried forward from the original completed CSVs with source hashes and backups; the 50 q007/q008 rows per reviewer remain blank for new independent human review. No new grades were generated by the carry-forward script.

## Research basis

- [Grover and Leskovec, *node2vec: Scalable Feature Learning for Networks* (KDD 2016)](https://cs.stanford.edu/~jure/pubs/node2vec-kdd16.pdf): biased random walks and neighborhood prediction motivate the structural baseline.
- [Veličković et al., *Graph Attention Networks* (ICLR 2018)](https://openreview.net/pdf?id=rJXMpikCZ): attention-based neighborhood aggregation motivates the independent and hybrid encoders.
- [Rendle et al., *BPR: Bayesian Personalized Ranking from Implicit Feedback* (UAI 2009)](https://proceedings.mlr.press/r7/rendle09a.html): the implemented pairwise `softplus(negative - positive)` objective is the stable form of negative log sigmoid of the score margin.
- [PyG Node2Vec implementation](https://pytorch-geometric.readthedocs.io/en/2.7.0/_modules/torch_geometric/nn/models/node2vec.html), [PyG GATConv documentation](https://pytorch-geometric.readthedocs.io/en/stable/generated/torch_geometric.nn.conv.GATConv.html), and [PyG installation matrix](https://pytorch-geometric.readthedocs.io/en/stable/install/installation.html): check operator and wheel compatibility before experiments. Standard `GATConv` without `edge_dim` ignores relation types, and standard PyG Node2Vec uses an unweighted projection.

The proposed Node2Vec–GAT combination is a WANDARAYA integration hypothesis. It is not a validated improvement until the controlled E4 versus E5 comparison has been run on genuine held-out judgments.

## Controlled validation comparison, 2026-12-13

`scripts.evaluate_graph_recommenders` now validates all graph, review, label, semantic-vector, Node2Vec, and GAT artifact bindings before comparing the semantic baseline, direct taxonomy rule, Node2Vec, independent GAT, hybrid GAT, and an explicitly uncalibrated equal-weight semantic/graph fusion. It recomputes BGE query-to-attraction cosine scores offline, reconstructs each GAT ranking head from its checkpoint, reports per-query rankings plus pairwise accuracy, NDCG@5, Precision@5 and MRR, and produces deterministic query-level percentile bootstrap intervals. Test evaluation is refused unless `--allow-test-evaluation` is supplied.

The validation-only run is recorded in `data/reports/graph_validation_comparison_v3.json`. Across two validation queries and 84 preference pairs, the semantic baseline achieved macro pairwise accuracy 0.8875 and NDCG@5 0.6540. Independent GAT achieved 0.7261 and 0.4628; Node2Vec achieved 0.5386 and 0.2210; hybrid GAT achieved 0.4636 and 0.1453. Equal-weight fusion used independent GAT, achieved pairwise accuracy 0.8250, and did not improve semantic NDCG@5. The test split remains sealed. These are judged-pool metrics over a candidate universe pooled from semantic retrieval, Node2Vec, and reproducible background sampling; they do not measure full-corpus recall. With only two validation queries, confidence intervals are unstable, so these results do not support production graph ranking or a general accuracy claim.

## Expanded human labels, 2026-12-13

`review_v4` froze 103 query groups and 2,520 candidates per reviewer. Both independent reviews passed frozen-context validation and produced 540 human-adjudicated disagreements. Twenty-two queries initially had no judged positive. A separately frozen targeted supplement added 1,102 non-duplicate candidates from deeper semantic/Node2Vec retrieval, direct taxonomy matches, and reproducible background sampling. Six queries gained human-positive candidates; sixteen remained all-negative after both review rounds.

The combined packet retains all 3,622 final judgments. The hash-bound `graph_no_positive_policy_v1` excludes only those sixteen proven zero-positive queries from pairwise training while preserving them for abstention and failure analysis. `labels_v4` contains 6,973 verified preference pairs from 87 balanced query groups: 4,449 train pairs across 59 queries, 1,340 validation pairs across 13 queries, and 1,184 still-sealed test pairs across 15 queries. No positive labels were manufactured, and production ranking remains unchanged.

## All-node features and multi-seed validation, 2026-12-14

`scripts.build_graph_taxonomy_vectors` created `artifacts/graph_features/2026-12-v2-all-nodes` without changing PostgreSQL or Qdrant. It preserves the 1,056 verified attraction vectors and encodes all 55 activity, category, district, and province nodes with the same frozen `BAAI/bge-large-en-v1.5` model. The resulting artifact has 1,111 normalized 1,024-dimensional vectors and is bound to the frozen graph digest.

Retraining with those vectors improved the graph experiment, but did not surpass semantic retrieval. On the 13 balanced validation queries, semantic retrieval achieved macro pairwise accuracy 0.8660, NDCG@5 0.8009, Precision@5 0.6615, and MRR 0.9308. The best hybrid seed achieved 0.6837, 0.5593, 0.4923, and 0.6430 respectively. Three hybrid seeds produced pairwise accuracy from 0.6450 to 0.6837 and NDCG@5 from 0.3822 to 0.5593, showing meaningful seed sensitivity. The reports are `data/reports/graph_validation_comparison_all_nodes_v1.json`, `graph_validation_comparison_all_nodes_hybrid_seed7.json`, and `graph_validation_comparison_all_nodes_hybrid_seed2026.json`.

`scripts.calibrate_graph_fusion` fitted graph-score Platt scaling on train judgments and selected the semantic/graph weight on validation with a no-pairwise-regression guard. The selected artifact, `artifacts/graph_fusion/2026-12-v5-all-nodes`, assigns semantic weight 1.0 and graph weight 0.0. Therefore the current graph model must not be enabled in production and the sealed test split must remain unopened. The next graph-model experiment should add query-text conditioning and be compared on validation under the same fixed candidate universe; only a frozen configuration that passes the semantic guard may be evaluated once on test.

`scripts.train_tourism_gat` accepts explicit `--seed`, `--learning-rate`, `--weight-decay`, `--max-epochs`, `--patience`, and `--dropout` arguments so future experiments can be reproduced without source edits.

## Query-aware GAT experiment, 2026-12-14

`scripts.train_query_aware_tourism_gat` and `app.graph_recommendation.query_aware_training` add a separate, auditable query-text-conditioned experiment without changing the original GAT trainer. Query text is encoded with the same frozen `BAAI/bge-large-en-v1.5` model as attraction vectors, is checked for exact query coverage, dimension, finite values, and unit norm, and is combined with verified preference-node embeddings. Checkpoints save graph and query embedding matrices, stable indices, input hashes, configuration, metrics, and an artifact manifest. Test loss remains sealed unless explicitly requested.

The first architecture projected query text into graph space but omitted a direct query-to-attraction semantic path. Its seed-42 validation result was worse than the existing hybrid GAT: pairwise accuracy 0.6263 and NDCG@5 0.3544. It is retained as `artifacts/gat/2026-12-v6-query-aware/hybrid-seed42` and rejected.

The corrected `query_aware_semantic_skip_v2` architecture adds raw query-to-attraction cosine similarity as a semantic skip connection and learns the graph branch as a residual. Its seed-42 validation loss fell to 0.4417, but its rankings exactly matched semantic retrieval: pairwise accuracy 0.8660, NDCG@5 0.8009, Precision@5 0.6615, and MRR 0.9308. Therefore the lower loss reflects score-margin scaling, not improved ordering. The graph residual has not demonstrated incremental value, the test split remains sealed, and production must remain semantic-only. Evidence is in `data/reports/graph_validation_comparison_query_aware_seed42_v1.json` and `graph_validation_comparison_query_aware_semantic_skip_seed42_v1.json`.

## Per-query error analysis, 2026-12-14

`scripts.analyze_graph_query_errors` compares validation rankings using paired query-level bootstrap intervals, conservative win/tie/regression classification, top-five overlap, mean rank shift, and Kendall disagreement. It refuses reports that opened the test split and warns that discovered validation query IDs cannot be used as production routing rules.

Across all 13 balanced validation queries, hybrid GAT produced zero conservative improvements, three mixed outcomes, and ten regressions. Every hybrid aggregate delta confidence interval was below zero: mean pairwise accuracy delta -0.1823 (95% CI -0.2546 to -0.1071), mean NDCG@5 delta -0.2417 (-0.3569 to -0.1140), mean Precision@5 delta -0.1692 (-0.2769 to -0.0462), and mean MRR delta -0.2877 (-0.4634 to -0.1192). Ten regressed or mixed queries also had less than 60% top-five overlap with semantic ranking. Query-aware GAT tied semantic retrieval and reproduced its exact complete ranking on all 13 queries. Consequently, neither model supports graph routing, production remains semantic-only, and the sealed test split should not be opened for these configurations. The auditable outputs are `data/reports/graph_query_error_analysis_v1.json` and `.csv`.

## Expanded grouped review packet, 2026-12-14

`review_v5` freezes all 2,000 rows in `queries.v5.csv` and 49,293 unique query-attraction candidates. Each reviewer receives the same candidate universe in an independently randomized order with all grading fields blank. Candidate selection uses up to ten semantic results, ten Node2Vec results, and five reproducible background/shortfall samples per query. No relevance grades were generated.

The query file contains twenty consecutive template families of one hundred context variants. `prepare_graph_human_review --family-block-size 100` therefore assigns complete families, rather than individual query IDs, to deterministic random splits. The frozen packet contains fourteen train families (1,400 queries), three validation families (300 queries), and three sealed-test families (300 queries), with zero family leakage. The pool digest and reviewer coverage were verified. These are designed/template variants, not evidence of 2,000 independent real-user intents; results must retain that limitation, and reviewer labels must still be produced independently by humans.
