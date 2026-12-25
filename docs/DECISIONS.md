# Assumptions and design decisions

## Assumptions

- There are tens to hundreds of flags, not millions.
- One backend process runs at a time.
- The environments are fixed: `dev`, `staging` and `prod`. A new flag is off unless you turn it on.
- Tenant IDs come from the calling service. The app checks their format, not whether the tenant exists.
- Flags are only on or off. There are no percentage rollouts or schedules.

## Decisions

### In-memory storage, no database

- **Why:** nothing to install, and the whole flow works end to end.
- **Trade-off:** data is lost on restart and can't be shared between processes.
- The services depend only on the repository interfaces, so adding a database means new repository classes, not new rules.

### No authentication or permissions

- **Why:** out of scope for the MVP.
- **Trade-off:** anyone who can reach the API can change any flag, including in `prod`. `X-User-Name` is trusted as sent and is used only as a label in the audit log.
- The confirmations in the dashboard prevent mistakes. They are not security.

### Concurrency: one lock for changes, none for evaluation

FastAPI runs the routes in parallel threads.

- **Changes run one at a time.** Two creates with the same key can't both succeed, and no update is lost.
- **A change edits a copy and then replaces the flag.** Evaluation sees the old flag or the new one, never a mix, so it needs no lock.
- **Trade-off:** the lock works inside one process only. With several processes, the database would do this with transactions.

### Audit and logs are separate

| | Audit log | Application logs |
| --- | --- | --- |
| For | Users: who changed what | Developers: what the server is doing |
| Where | `GET /audit` and the dashboard | The server's terminal |
| User name | Yes | No, because it is personal data |
| Evaluations | No | Only at `DEBUG` |

- The change and its audit entry are written under the same lock, so the audit log is in the same order as the changes.
- **Trade-off:** the audit log is also in memory, and keeps only the newest 1000 entries.

### No cache for evaluation

- **Why:** the data is already in memory, and turning a flag off takes effect on the next call.
- **Trade-off:** every check is an HTTP call, so the calling service needs a default value for when this service is down.

### Evaluation returns only `true` or `false`

- **Why:** the simplest answer for a caller to use.
- **Trade-off:** extra fields, such as a reason, would need a new endpoint.

### A tenant's setting wins over the value for everyone

- **Why:** you can turn a flag on or off for one customer.
- **Trade-off:** changing the value for everyone does not change those tenants. The dashboard shows them next to the switch.

### Search in the browser, other filters in the API

- **Why:** the list is small, so searching the loaded flags is instant.
- **Trade-off:** with thousands of flags, search and paging should move to the API.

## In production

- **PostgreSQL** for flags and the audit log: data survives restarts, and several backend instances can share it.
- **Login (SSO) and permissions**, for example with AWS Verified Permissions: developers can change `dev` and `staging`, and only admins can change `prod`. Services would use their own identity.
- **A short cache or a client library** for evaluation, once the data is in a database. Changes would then take a few seconds to arrive.
