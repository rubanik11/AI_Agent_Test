# AI Document Agent

Production-ready Retrieval-Augmented Generation (RAG) service for enterprise document search powered by Microsoft Azure OpenAI and Postgres pgvector.

## Key Features
- Multi-format ingestion: PDF, DOCX, PPTX, XLSX, TXT, CSV, HTML (layout-aware where feasible)
- Configurable chunking and embedding pipeline with Azure OpenAI embeddings
- Vector search abstraction (Postgres + pgvector by default)
- Policy engine for deny/mask/limit/transform rules applied to input/output/retrieval
- Admin-configurable system prompt and safety settings via REST API
- Structured logging, correlation IDs, and error envelopes
- REST API (+ minimal CLI) for ingestion, configuration, and chat with streaming support
- Dockerized deployment with automated Alembic migrations

## Repository Layout
```
app/
  api/          # FastAPI routers and schemas
  config/       # Settings & persisted configuration manager
  db/           # SQLAlchemy models & Alembic migrations
  ingest/       # File validation, parsing, chunking, ingestion service
  llm/          # Azure OpenAI client, RAG pipeline, conversation storage
  policies/     # Policy rule models & enforcer
  retrieval/    # Vector store abstraction and Postgres implementation
  tests/        # Smoke/unit tests
  utils/        # Logging and error utilities
cli/            # Optional Typer CLI (`python -m app.cli ...`)
docker-compose.yml
Dockerfile
README.md
.env.example
```

## Prerequisites
- Python 3.11+
- Docker / Docker Compose v2
- Azure OpenAI resource with:
  - Chat deployment (e.g. `gpt-4o`)
  - Embedding deployment (e.g. `text-embedding-3-large`)
- Postgres 15+ with the `pgvector` extension (Docker compose uses `pgvector/pgvector` image)

## Configuration
Copy `.env.example` to `.env` and fill in your values:

```
cp .env.example .env
```

Key variables:
- `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`
- `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`
- `DATABASE_URL` (`postgresql+asyncpg://user:pass@host:port/db`)
- `API_KEYS` comma-separated list for API key auth (optional)
- `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP`, `RAG_DEFAULT_TOP_K`

## Local Development
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export $(grep -v '^#' .env | xargs)  # or use a tool like direnv
alembic upgrade head
uvicorn app.main:app --reload --port 8080
```

### Running Tests
```
pytest
```
Tests cover chunking overlap, policy enforcement, and core RAG orchestration with stubs. Configure test settings via `.env` if needed.

## Docker Deployment
```bash
docker compose up --build
```
This spins up:
- `db`: Postgres with pgvector (`postgresql://postgres:postgres@localhost:5433/ai_agent`)
- `api`: FastAPI service exposed on `http://localhost:8080`

The container entrypoint runs Alembic migrations before starting Uvicorn.

## API Reference
All responses use structured errors `{code, message, correlationId, details}` for failure cases.

### Health
```
GET /health
```

### Configuration
```
GET /config
PUT /config/system-prompt        {"system_prompt": "..."}
PUT /config/constraints          {"constraints": [...]}
PUT /config/rag                  {"retrieval_top_k": 8, "chunk_size": 768, "chunk_overlap": 128}
PUT /config/safety               {"enabled": true, "policies": [...]}
```

### Ingestion
```
POST /ingest                     multipart/form-data (file)
GET  /ingest/status?id=<job_id>
DELETE /ingest/source?id=<source_id>
```
Example:
```bash
curl -X POST http://localhost:8080/ingest \
  -H "X-API-Key: admin-key-1" \
  -F "file=@docs/handbook.pdf"
```

### Chat / Retrieval
```
POST /chat
Body:
{
  "messages": [{"role": "user", "content": "What is the reimbursement policy?"}],
  "session_id": "optional-uuid",
  "constraints_override": [...],
  "system_prompt_override": "...",
  "top_k": 6,
  "temperature": 0.2
}
```
Streaming responses are available via `POST /chat?stream=true` (plain text stream ending with aggregated citations).

Each answer appends `Sources: file (page ...)` compiled from retrieved chunks. Policy violations return `POLICY_BLOCKED` errors.

## CLI Usage (Optional)
Simple helper around the REST API:
```
python -m app.cli ingest ./docs/guide.pdf --base-url http://localhost:8080 --api-key admin-key-1
python -m app.cli chat "List onboarding steps" --base-url http://localhost:8080 --api-key admin-key-1
```

## Extensibility & Notes
- Vector store abstraction (`app/retrieval/vector_store/base.py`) enables swapping Postgres for Supabase or Weaviate—implement the protocol and wire via dependency overrides.
- Policy engine supports `deny`, `mask`, `limit`, and `transform` rules targeting `input`, `output`, `retrieval`, or `tools`. Rules are ordered by priority.
- Logging uses structured JSON via `structlog`; inject `X-Correlation-ID` header per request to correlate events.
- HTML ingestion sanitizes script/style tags; antivirus hooks can be added via `IngestService` extension points.
- For multi-region deployments, front with API gateway enforcing OAuth or mTLS; API keys here serve as a lightweight example.

## RAG Tuning Tips
1. Increase `chunk_size` for longer passages (e.g., `896`) and adjust `chunk_overlap` (10–20% of chunk size) to maintain continuity.
2. Tune `retrieval_top_k` and optionally add re-ranking before LLM call for higher precision on large corpora.
3. Consider hybrid search by adding BM25 / keyword filters in `VectorStore.search` implementation.
4. Monitor token usage via `usage` payload; cap `temperature` for deterministic enterprise responses.

## Migration Management
Generate new migrations with Alembic:
```
alembic revision -m "add new table"
alembic upgrade head
```
Ensure `DATABASE_URL` is exported prior to running Alembic commands.

---
For production rollouts, wire application logs and metrics into your existing observability stack (e.g., Azure Monitor) and configure Azure OpenAI rate limits via the provided retry/backoff settings.
