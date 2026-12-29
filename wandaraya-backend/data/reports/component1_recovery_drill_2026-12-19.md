# Component 1 Recovery Drill

Date: 2026-12-19  
Stack: Docker Compose cutover profile

## Backup evidence

- PostgreSQL custom-format dump created successfully.
- Dump size: 21.2 MB.
- `pg_restore -l` completed and reported 622 TOC entries.
- Backup file is retained outside Git under `data/reports/` and must not be committed.

## Service checks after restart

| Service | Evidence | Result |
|---|---|---|
| PostgreSQL | Compose healthcheck | Healthy |
| FastAPI cutover | `GET /health` | `200 OK`; DB, Redis, and Qdrant healthy |
| Redis | `redis-cli ping` | `PONG` |
| Qdrant replacement | `get_collections()` | `sri_lanka_attractions_staging` available |
| MinIO | `GET /minio/health/live` | `200 OK` |
| Airflow | `GET /api/v2/monitor/health` | `200 OK`; metadata, scheduler, triggerer, and DAG processor healthy |

Redis, Qdrant replacement, MinIO, and Airflow were restarted individually and remained healthy.
