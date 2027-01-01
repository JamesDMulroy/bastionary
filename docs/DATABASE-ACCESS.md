# Database access and row-level security

Decision, 2026-12-31: Bastionary does not use Postgres row-level security
(RLS). Tenant isolation is enforced in the application, and no one but the
application can reach the database.

## Why not RLS

RLS protects tables that several database roles can read, for example when
browsers or tenants query Postgres directly through PostgREST, Supabase or
pg_graphql. Bastionary has none of that:

- The database has one role: the one the API connects as
  (`BASTION_POSTGRES_USER`). Migrations create no other role and grant
  nothing to anyone.
- In `docker-compose.yml` the `db` service publishes no port. Only the
  `api` container can open a connection.
- No dependency exposes tables over HTTP.
- Every request reaches data through the API, which checks who is asking
  and which tenant, organisation, team or app the row belongs to.

With a single role, RLS would only repeat the application's checks against
the same role that already owns every table, and the application would have
to set a per-request tenant setting on each connection to make it work. It
adds a failure mode without adding a boundary.

## Which tables are visible, and to whom

| Who | What they can see |
|---|---|
| The API's database role | Every table. It owns them. |
| Any other database role | Nothing. None is created or granted. |
| A browser, SDK, CLI or tenant | No table. Only API responses, after the API's own checks. |

Inside the API, rows are scoped by owner columns (`tenant_id`, `org_id`,
`app_id`, `user_id`, `owner_id`) or through a parent row (for example
`webhook_deliveries` through `webhook_endpoints`). These tests check the
scoping:

- `tests/auto/test_tenant_scoping.py` and `tests/auto/test_tenant_isolation_real.py`:
  one tenant cannot read or change another tenant's rows.
- `tests/auto/test_rest_idor.py` and `tests/auto/test_command_idor.py`:
  REST routes and CLI commands refuse objects the caller does not own.
- `tests/auto/test_public_routes_are_declared.py`: every route that answers
  without a login is listed, and every other GET refuses an anonymous caller.

## When to revisit

Adopt RLS, and update this page, if any of these becomes true:

- a second database role appears (a read replica user, an analytics user,
  a reporting tool with its own login);
- anything outside the API connects to the database;
- a layer that serves tables directly (PostgREST, Supabase, pg_graphql,
  Hasura) is added.

`tests/auto/test_database_access_boundary.py` fails when the first or third
happens in the code, so the decision is made again on purpose.
