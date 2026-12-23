# Architecture

## Layers

```
HTTP request
   │
   ▼
api/routes      thin: parse the request, call one service method, return the result
   │
   ▼
services        business rules (create, update, evaluate, audit)
   │            uses the repository *interfaces* only
   ▼
domain          plain data (Flag, Status, AuditEntry) and the repository interfaces
   ▲
   │
repositories    storage implementation (in memory today)
```

The services don't know about HTTP, and they don't know where data is stored. The repositories don't know about business rules.

## Folders

```
backend/app/
  main.py              creates the app, CORS, error-to-HTTP mapping, routers
  api/
    routes/flags.py    flag endpoints
    routes/audit.py    audit endpoint
    schemas.py         request bodies
    dependencies.py    creates the shared service and reads the user header
  services/
    flag_service.py    business rules
    audit.py           @audited decorator (writes one audit entry per change)
  domain/
    models.py          Flag, EnvironmentState, Status, AuditEntry
    repositories.py    FlagRepository and AuditRepository interfaces
    errors.py          NotFoundError, ConflictError
  repositories/
    memory.py          in-memory implementations of the interfaces

frontend/src/
  App.jsx              state, data loading, wiring
  api/client.js        all HTTP calls
  components/          table, filters, modals, audit log
```

## How a flag is stored

Each flag has three environments. Each environment has:
- `enabled`: on/off for everyone
- `tenant_overrides`: a map of tenant ID → on/off

## Evaluation rule

```
if tenant_id is given and the tenant has an override → use the override
else                                                 → use the environment's enabled value
```

## Audit

`@audited("...")` wraps a service method. After the method succeeds, it writes one entry with the actor, action, flag key, environment, tenants and time. If the method raises an error, nothing is written.

## Request flow example: evaluate

1. `GET /flags/new-checkout/evaluate?env=prod&tenant_id=123`
2. `routes/flags.py` → `service.evaluate(...)`
3. `flag_service.py` → repository loads the flag → returns the override or the global value
4. The route returns `true` or `false`
