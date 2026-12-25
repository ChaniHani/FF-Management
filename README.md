# Feature Flags

A small feature flag service. People manage flags in a React dashboard, and other services ask a FastAPI backend whether a flag is on.

- [Usage guide](docs/USAGE.md): the dashboard, and calling the API from a service, Bruno or Postman
- [Architecture](docs/ARCHITECTURE.md)
- [Assumptions and design decisions](docs/DECISIONS.md)

## Run

You need [uv](https://docs.astral.sh/uv/) and Node.js 20.19+ or 22.12+.

**Backend**, on http://127.0.0.1:8000:

```
cd backend
uv run uvicorn app.main:app --reload
```

**Frontend**, in a second terminal, on http://localhost:5173:

```
cd frontend
npm install
npm run dev
```

Data lives in memory, so restarting the backend clears all flags and the audit log.

## Tests

```
cd backend
uv run python -m pytest                    # all 76 tests
uv run python -m pytest tests/unit         # services and storage, no HTTP
uv run python -m pytest tests/integration  # HTTP requests through the whole app, no server or database
uv run python -m pytest tests/e2e          # a real server and real HTTP calls
```

## Linters

```
cd backend
uvx ruff check app tests
uvx ruff format --check --line-length 100 app tests
uvx --with pydantic --with pydantic-settings --with fastapi mypy --python-executable .venv/bin/python app

cd ../frontend
npm run lint
```

## Environment variables

All are optional.

| Variable | Default | Purpose |
| --- | --- | --- |
| `FF_CORS_ORIGIN_REGEX` | any `localhost` / `127.0.0.1` port | Which browser addresses may call the backend |
| `FF_DEFAULT_ACTOR` | `demo-user` | Name in the audit log when `X-User-Name` is missing |
| `FF_AUDIT_MAX_ENTRIES` | `1000` | How many audit entries are kept |
| `FF_LOG_LEVEL` | `INFO` | `DEBUG` also logs every evaluation |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend address used by the dashboard |
