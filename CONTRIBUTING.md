# Contributing to Stratum-Python

Thank you for contributing to Stratum-Python!

## Architectural Rules
1. **Zero Public Ports:** `0.0.0.0` and `::` port bindings are prohibited (`127.0.0.1` loopback is restricted strictly to `--profile standalone`).
2. **Explicit Profiles:** All Compose services must declare explicit `profiles:` (`multi-org`, `multi-org-dedicated`, `unique-org`, `unique-org-dedicated`, `standalone`, `multi-org-worker`). Never reintroduce `all`.
3. **Persistence & Cache Boundaries:** Standard deployments connect to PostgreSQL via `stratum-database-nginx:5432` and Valkey 8.1 via `valkey:6379`; dedicated/standalone modes confine `postgres`, `valkey`, and `worker` inside `app_internal` (`internal: true`).
4. **Immutable Hardening:** Containers run as non-root `appuser` (`1000:1000`) with `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, and no `:latest` image tags.
