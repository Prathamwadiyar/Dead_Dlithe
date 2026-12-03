# ATLAS Deployment Guide

## Docker Compose (Recommended)

1. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` (and optionally `GITHUB_DEFAULT_TOKEN`).
2. Start all services:
```bash
docker compose up --build -d
```
3. Verify health:
```bash
curl http://localhost:8000/api/health
```

## Persistent Storage
- `postgres_data`: PostgreSQL database volume.
- `atlas_storage`: Cloned repositories, temporary archives, and FAISS vector indexes.

## Rollback
```bash
docker compose down
git checkout <previous-tag>
docker compose up --build -d
```
