# Component 1 Security Review

Date: 2026-12-19

## Verified

- `.env` is not tracked by Git.
- No literal provider credentials were found by the repository scan of `HEAD`.
- Unified context engine, experimental reranking, and production ranking flags are disabled.
- The cutover API and Airflow health endpoints return `200 OK`.
- Recovery and restart checks completed for the stateful services.

## Required operator action

Rotate all credentials that were used or exposed during development before any external deployment:

- Google Places API key
- OpenWeather API key
- Groq/Gemini keys
- Unified Context/LangGraph tokens
- Airflow API token
- Any PostgreSQL, Redis, or MinIO password reused outside local development

After rotation, update the local secret store (never commit `.env`), recreate the cutover services,
and rerun the health and API smoke checks. This document must not be marked fully closed until the
operator records the rotation date and provider confirmation outside the repository.
