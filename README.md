# Transit — Backend

Microservices backend for **Transit**, a human-in-the-loop Post-Quantum Cryptography (PQC) discovery, audit, and single-file migration co-pilot.

## Architecture

All services run inside Docker Compose behind a Traefik API gateway (`http://localhost:8000/api/v1`).

| Service | Port | Responsibility |
| :--- | :--- | :--- |
| `gateway` (Traefik v2.11) | `8000` / `8080` | Routing, `/api/v1` prefix stripping, CORS, healthchecks |
| `accounts` | `8001` | Email/password, Google & GitHub OAuth, rotating `HttpOnly` refresh cookies, OAuth token cycling, set/update/reset password |
| `repositories` | `8002` | GitHub repo sync, repo CRUD, raw file fetching |
| `scans` | `8003` | Zipball download, Python AST / Tree-Sitter / regex scanning, scan history & findings |
| `intelligence` | `8004` | RAG-grounded audit & single-file migration planning (Ollama + Qdrant), syntax-gated Git branch push |
| `postgres` (`postgres:17-alpine`) | `5432` | Separate databases for `accounts`, `repositories`, and `scans` |
| `qdrant` | `6333` | Vector store for NIST PQC & `liboqs-python` reference guidance |

## Capabilities & Current Limitations (v1.0)

**What it can do**
- Full auth stack: email/password, Google OAuth, GitHub OAuth, 30-min JWT + 30-day rotating `HttpOnly` refresh cookie, OAuth provider token cycling, set/update password, and forgot/reset password (hashed single-use tokens, revokes all active devices, SMTP-ready with dev stdout fallback).
- Static detection using Python AST (imports, module-qualified calls, short literals, deduplicated), Tree-Sitter for Go/JS/TS/Java, and regex fallback for other languages.
- Deterministic (`temperature=0.0`) RAG-grounded audit filtering against NIST FIPS 203/204/205 and SP 800-131A guidance.
- Single-file draft migrations grounded in real `liboqs-python` APIs (`ML-KEM-768`, `ML-DSA-65`) and stdlib `hashlib`, syntax-validated with `ast.parse`, pushed to an isolated `pqc-migration-*` branch with native `git diff`.

**What it cannot do yet**
- No multi-file / cross-file refactoring (callers, imports, and tests across other files are not updated).
- No runtime or test-suite verification against the target repository (syntax check only).
- No wire-format / live-data backwards-compatibility migration.
- No automated GitHub Pull Request creation (pushes a branch for manual PR review).
- No persisted migration plans in Postgres (returned per request only).
- No automated test suite or CI workflow yet.

## Prerequisites

- Docker Desktop
- [Ollama](https://ollama.com/) running natively on the host with your configured chat & embedding models pulled (defaults: `llama3` and `nomic-embed-text`)

## Setup & Run

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY`, Google OAuth, and GitHub OAuth credentials.
2. Start all services and apply Alembic migrations automatically:
   ```bash
   docker compose up --build -d
   ```
3. Verify health via Traefik dashboard (`http://localhost:8080`) or container status (`docker compose ps`).

## Database Migrations (Docker-only)

Migrations run automatically on startup via the `migrations` service. To generate a new migration after editing a model:
```bash
docker compose run --rm -T migrations alembic -c services/accounts/alembic.ini revision --autogenerate -m "describe change"
docker compose up --build -d migrations accounts
```

## Re-seeding Qdrant Knowledge Base

`intelligence` auto-seeds Qdrant on startup when the collection is empty. To force a clean re-seed after editing `services/intelligence/rag/seed_data.py`:
```bash
curl -X DELETE http://localhost:6333/collections/pqc_knowledge_base
docker exec transit-intelligence python -m services.intelligence.rag.seed_data
```

## Email / SMTP

Leave `SMTP_HOST` unset in local development (`DEBUG=true`) to print password-reset links to `docker logs transit-accounts`. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM` to send real emails via any SMTP provider (e.g., Resend, Brevo, SendGrid, or Gmail App Password).
