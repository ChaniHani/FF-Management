# Architecture

## High-level context

The system turns features on or off per environment and per tenant: a React/MUI dashboard manages the flags and a FastAPI backend keeps them in memory, and both the dashboard and other services talk to the backend over REST/JSON.

## Layers

```
Dashboard (React)          Other services
        │  /flags, /audit         │  /flags/{key}/evaluate
        └────────────┬────────────┘
                     ▼
routers/        check the input, call one service method, return the response
                     ▼
services/       the rules
                     ▼
repository.py   storage interfaces + in-memory implementations
```

Services know nothing about HTTP, and the repository knows nothing about the rules.

## Key files

```
backend/app/
  main.py                      creates the app and connects the layers; error handlers
  routers/evaluation.py        the endpoint services call
  routers/flags.py, audit.py   the endpoints the dashboard calls
  services/flag_service.py     create, change, delete, evaluate
  services/audit_service.py    the audit log and the @audited decorator
  models.py                    Flag, AuditEntry, and the evaluation rule
  schemas.py                   request and response models, input validation
  repository.py                storage
frontend/src/
  App.jsx                      state and data loading
  api/client.js                all HTTP calls
  components/                  table, dialogs, filters, audit log
```

## Data model

```
Flag
  key                    unique, case-sensitive
  environments           dev, staging, prod
    enabled              the value for everyone
    tenant_overrides     tenant ID -> on / off

AuditEntry
  id, actor, action, flag_key, environment, tenants, enabled, timestamp
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/flags/{key}/evaluate` | Is the flag on? Called by services |
| GET, POST | `/flags` | List flags, create a flag |
| GET, DELETE | `/flags/{key}` | Get or delete a flag |
| PATCH | `/flags/{key}/environments/{env}` | Turn on or off, for everyone or for some tenants |
| DELETE | `/flags/{key}/environments/{env}/tenants/{tenant_id}` | Remove a tenant's setting |
| GET | `/audit` | Recent changes |
| GET | `/health` | Is the server running? |

## Data flow: evaluating a flag (the hot path)

1. `routers/evaluation.py` checks the key, `env` and `tenant_id`.
2. `FlagService.evaluate` gets the flag from the repository, or returns 404.
3. `EnvironmentState.evaluate` applies the rule: the tenant's own setting if it has one, otherwise the value for everyone.

This is two dict lookups, so it stays fast as flags and tenants grow. It takes no lock and writes no audit entry.

## Data flow: changing a flag

1. The router checks the input and reads the user's name from `X-User-Name`.
2. `@audited` takes the write lock.
3. `FlagService` changes a copy of the flag and saves it.
4. `@audited` writes one audit entry and releases the lock. If the change failed, nothing is written.
