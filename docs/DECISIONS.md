# Assumptions and design decisions

## Assumptions (MVP)

- **Users are not authenticated.** The `X-User-Name` header is trusted and only labels the audit log. Real login (e.g. OAuth/SSO) comes later.
- **Small data set.** Tens to hundreds of flags, not millions, so simple reads and writes are enough.
- **One backend process.** Storage is in one process's memory.
- **Three environments.** `dev`, `staging`, `prod` are fixed in code.
- **Tenant IDs are plain strings** of letters, digits, `-` and `_`.
- **Flags are small.** No rollout percentages, targeting rules or schedules yet.

## Decision: data is kept in memory

**Why:** it's the fastest way to get the whole flow working. There's nothing to install, no schema to design, and tests run without a database.

**Cost:** all data is lost on restart, and it can't be shared between processes.

**How we keep the option open:** the services use the `FlagRepository` and `AuditRepository` interfaces only. Swapping storage means writing a new class with the same methods and changing one line in `api/dependencies.py`.

## Production choice: PostgreSQL

In a real deployment, we would store flags and the audit log in PostgreSQL.

Why PostgreSQL:
- **Data survives restarts**, and several backend instances can share it.
- **Changes can be made safely at the same time.** Two people editing the same flag, or two creates with the same key, are handled by the database (a unique constraint on `key`, and row locks for updates).
- **Audit history is reliable.** It can be queried by user, flag, or date, and it's easy to keep long-term.
- **Familiar and well supported.** Easy to back up, monitor, and host.

Sketch of tables:

```
flags(key PRIMARY KEY)
environment_states(flag_key, env, enabled, PRIMARY KEY(flag_key, env))
tenant_overrides(flag_key, env, tenant_id, enabled, PRIMARY KEY(flag_key, env, tenant_id))
audit_entries(id, actor, action, flag_key, env, tenants, details, created_at)
```

## Possible alternative: Redis

Redis is very fast and suits reading flags often, which is the typical load for flag checks. It's a good **read cache** in front of PostgreSQL, but a weaker choice as the only store, because data durability and querying are less strong.

## Authorization: AWS Verified Permissions (Cedar)

The MVP has no real permissions, so anyone can change any flag. In production, we would use **AWS Verified Permissions (AVP)**, a managed policy service that uses the Cedar language.

Why AVP:
- **Permissions live in policies, not in code.** Changing who can do what doesn't need a code change or a deploy.
- **Per-user and per-role rules**, e.g. "developers can change `dev` and `staging`, only admins can change `prod`", or "only the on-call team can change flags for tenant X".
- **Decisions are checked the same way everywhere.** Every API call asks AVP "can this user do this action on this flag and environment?" before the service runs.
- **Auditable.** Policy changes are versioned and can be reviewed.

How it would fit the code:
- Authentication (e.g. SSO/OIDC) identifies the user. The `X-User-Name` header is replaced by a verified token.
- A small authorization check runs in the API layer, before calling the service. The services and domain stay unchanged.
- Actions to check: `create`, `update`, `delete`, `evaluate`, `view_audit`. Resources: the flag, with its environment and tenant as context.

Example policy (Cedar, simplified):

```
permit (
  principal in Group::"developers",
  action == Action::"update",
  resource
) when { context.env in ["dev", "staging"] };

permit (
  principal in Group::"admins",
  action,
  resource
);
```

Note: `evaluate` is called by other services, not people. Those services would use their own identity (e.g. a service role or API key) and their own allowed actions.

## Other things to add in production

- Authentication (e.g. SSO/OIDC) and the authorization rules above.
- Caching or a short-lived cache for `evaluate`, since services call it often.
- Environments and their names stored in config rather than in code.
- Running several backend instances behind a load balancer (possible once storage is shared).
