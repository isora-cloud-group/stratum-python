# Contributing to Stratum-Python

Thank you for contributing to Stratum-Python!

## Architectural Rules
1. **Zero Public Ports:** `0.0.0.0` and `::` port bindings are prohibited (`127.0.0.1` loopback is restricted strictly to `--profile test`).
2. **Explicit Profiles:** All Compose services (`docker-compose.yml` & `docker-compose.outbound.yml`) must declare explicit `profiles:` (`delegated`, `isolated`, `test`, `delegated-worker`, `isolated-worker`, `test-worker`). Never reintroduce legacy profiles (`multi-org*`, `unique-org*`, `standalone`, `all`).
3. **Persistence & Cache Boundaries:** `delegated` deployments connect to PostgreSQL via `stratum-database-nginx:5432` and Org Valkey 8.1 (`valkey:6379`) with prefix ACLs; `isolated`/`test` modes confine `postgres`, `valkey`, and `worker-dedicated` strictly inside `app_internal` (`internal: true`).
4. **1:1 Env Parity & Hardening:** Maintain 1:1 `.env.example` <-> Compose variable parity, run non-root `appuser` (`1000:1000`), `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, and zero `:latest` image tags.
