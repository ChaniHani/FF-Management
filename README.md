# FF Management

A small feature flag service. A FastAPI backend stores flags, and a React dashboard manages them. Other services ask the API whether a flag is on.

- [Architecture](docs/ARCHITECTURE.md): how the code is split
- [Design decisions](docs/DECISIONS.md): why it's built this way, and what changes for production

## Run

Requirements: [uv](https://docs.astral.sh/uv/) and Node.js 20+.

**Backend** (http://127.0.0.1:8000, API docs at `/docs`):

```
cd backend
uv run uvicorn app.main:app --reload
```

**Frontend** (http://localhost:5173), in a second terminal:

```
cd frontend
npm install
npm run dev
```

To point the frontend at another API address, set `VITE_API_URL`.

**Tests:**

```
cd backend
uv run python -m pytest
```

> Data lives in memory. Restarting the backend (including `--reload` after a code change) clears all flags and the audit log.

## Main flow

1. **Create a flag** with a key. For each environment (`dev`, `staging`, `prod`), set on/off and an optional list of tenant IDs.
2. **Change a flag.** `PUT /flags/{key}/environments/{env}` with `{"enabled": true, "tenants": []}`.
   - Empty `tenants`: the switch applies to everyone in that environment.
   - `tenants: ["123", "456"]`: the switch applies only to those tenants.
3. **Other services check a flag.** `GET /flags/{key}/evaluate?env=prod&tenant_id=123` returns `true` or `false`.
   - If the tenant has its own setting, that wins.
   - Otherwise the environment-wide setting is used.
4. **Every change is logged.** `GET /audit` lists recent actions, newest first, with the user from the `X-User-Name` header.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/flags` | Create a flag |
| GET | `/flags?search=&env=&tenant_id=` | List flags, with optional filters |
| GET | `/flags/{key}/evaluate?env=&tenant_id=` | Check if a flag is on (`true`/`false`) |
| PUT | `/flags/{key}/environments/{env}` | Set on/off for everyone or for given tenants |
| DELETE | `/flags/{key}` | Delete a flag |
| DELETE | `/flags/{key}/environments/{env}/tenants/{tenant_id}` | Remove one tenant's setting |
| GET | `/audit` | Recent actions |

Example, creating a flag:

```
curl -X POST http://127.0.0.1:8000/flags \
  -H 'Content-Type: application/json' -H 'X-User-Name: alex' \
  -d '{"key": "new-checkout", "environments": {"dev": {"enabled": true, "tenants": ["acme"]}}}'
```

Example, checking a flag:

```
curl 'http://127.0.0.1:8000/flags/new-checkout/evaluate?env=dev&tenant_id=acme'
```

## Limits

- **No authentication.** `X-User-Name` is trusted as sent. It only labels audit entries, so keep this on your own machine.
- **No persistence.** All data is lost on restart.
- **Single process only.** Each worker would keep its own copy of the data.
