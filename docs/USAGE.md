# Usage guide

- [1. Using the dashboard](#1-using-the-dashboard)
- [2. Calling the API from a service](#2-calling-the-api-from-a-service-bruno--postman)

## 1. Using the dashboard

Start the backend and the frontend, then open http://localhost:5173.

| To do this | Do this |
| --- | --- |
| Set your name | Type it in **Acting as** and click **Switch**. The audit log records it. |
| Create a flag | Click **Add flag**, enter a key such as `new-auth`, turn on the environments you want, and click **Create flag**. |
| Turn a flag on or off for everyone | Use the switch in the table. |
| Turn a flag on or off for some tenants | Click **Edit**, set the switch, type tenant IDs such as `234, 567`, and click **Save**. |
| Remove a tenant's setting | Click the × on its chip. The tenant goes back to the value for everyone. |
| Delete a flag | Click **Delete**. |
| Find a flag | **Search by key** ignores case. **Environment** shows one environment. **Tenant ID** shows flags that have a setting for that tenant. |
| See who changed what | The **Audit log** panel lists the latest 50 changes, newest first. |

**What is on for a tenant?** If the tenant has a chip in that environment, the chip is the answer. If not, it is the **Everyone** value. Services get the same answer from the API below.

**Confirmations.** The dashboard asks before you delete a flag, remove a tenant's setting, change `prod`, or create a flag that is on in `prod`.

## 2. Calling the API from a service (Bruno / Postman)

A service calls one endpoint to ask whether a flag is on:

```
GET http://127.0.0.1:8000/flags/{key}/evaluate?env={env}&tenant_id={tenant_id}
```

| Input | Where | Required | Value |
| --- | --- | --- | --- |
| `key` | path | yes | the flag key, e.g. `new-auth` |
| `env` | query | yes | `dev`, `staging` or `prod` |
| `tenant_id` | query | no | e.g. `234` |

The response is `true` or `false`. No headers, login or body are needed.

### Steps in Bruno

Only the backend needs to be running.

1. Create a collection, then add a new HTTP request to it.
2. Create a flag that is on in `prod` only for tenant `234` (or do this in the dashboard):
   - Method and URL: `POST http://127.0.0.1:8000/flags`
   - **Body**, type JSON: `{"key": "new-auth", "environments": {"prod": {"enabled": true, "tenants": ["234"]}}}`
   - **Headers**, optional: `X-User-Name` = `alex`, the name for the audit log
3. Add a second request to evaluate the flag:
   - Method and URL: `GET http://127.0.0.1:8000/flags/new-auth/evaluate?env=prod&tenant_id=234`
4. Send it. The response is `true`.

Postman works the same way; the JSON body is under **Body → raw → JSON**.

### Examples

| Request | Status | Response |
| --- | --- | --- |
| `GET /flags/new-auth/evaluate?env=prod&tenant_id=234` | 200 | `true` |
| `GET /flags/new-auth/evaluate?env=prod&tenant_id=999` | 200 | `false` |
| `GET /flags/new-auth/evaluate?env=prod` | 200 | `false` |
| `GET /flags/nope/evaluate?env=prod` | 404 | `Flag 'nope' not found` |
| `GET /flags/new-auth/evaluate` | 422 | `query.env: Field required` |
| `GET /flags/new-auth/evaluate?env=qa` | 422 | `query.env: Input should be 'dev', 'staging' or 'prod'` |

Errors are JSON, with the message in `detail`. A 422 also lists the wrong fields in `errors`:

```json
{"detail": "query.env: Field required", "errors": [{"field": "query.env", "message": "Field required"}]}
```

The same call with curl:

```
curl 'http://127.0.0.1:8000/flags/new-auth/evaluate?env=prod&tenant_id=234'
```

All other endpoints are at http://127.0.0.1:8000/docs.
