# CLAUDE.md — Stratum-Python Guidelines & Architecture Directives

> **"Isolation by design, not by discipline."**

## Repository Overview
`stratum-python` packages a hardened **Python 3.12+ (FastAPI / Django / Flask / Celery)** microservice suite (`v3.1.0`) for the **Stratum Sovereign Multi-Tenant Architecture** operating as a **Tier 3 Consumer Workload**.

## Architectural Constraints (`v3.1.0`)
1. **Explicit Compose Profiles (Zero Unprofiled Services):**
   - Every service in `docker-compose.yml` and `docker-compose.outbound.yml` MUST declare explicit `profiles:` (`delegated`, `isolated`, `test`, `delegated-worker`, `isolated-worker`, `test-worker`). Legacy profiles (`multi-org*`, `unique-org*`, `standalone`, `all`) are forbidden.
   - Shared engine/worker services (`worker-dedicated`, `postgres`, `valkey`) must NOT carry a `-isolated`/`-test` suffix or static `stratum.mode` label so `stratum doctor` accurately tracks active modes.
2. **Linux Kernel Network Namespace Separation:**
   - `delegated`: `app-delegated` and `worker-delegated` attach ONLY to `tenant_network` (`stratum_${TENANT_ORG}_internal`, `external: true`).
   - `isolated`: `app-isolated` is dual-homed (`tenant_network` + `app_internal`), while `worker-dedicated`, `postgres`, and `valkey` attach **exclusively** to `app_internal` (`internal: true`, `enable_ipv6: false`).
   - `test`: `worker-dedicated`, `postgres`, and `valkey` stay strictly confined to `app_internal` (`internal: true`); `app-test` attaches to `app_internal` + `test_local` (`enable_icc=false`) binding `127.0.0.1:${APP_LOCAL_PORT:-8000}:8000` with `./src:/app/src:ro`.
   - Never declare `internal: true` on `external: true` networks (`tenant_network`, `stratum_outbound`).
   - `docker-compose.outbound.yml` attaches ONLY production web services (`app-delegated`, `app-isolated`) with explicit `profiles:` to `stratum_outbound`; never workers, engines, or `app-test`.
3. **Zero Public Ports & Shared Responsibility:**
   - Never publish ports on `0.0.0.0`, `::`, or public interfaces (`ADR-0007`). Loopback `127.0.0.1:${APP_LOCAL_PORT:-8000}:8000` is permitted solely on `--profile test`.
   - Describe isolation accurately as Linux kernel network namespaces + `DOCKER-USER` (never "physical isolation") and document Shared Responsibility within `stratum_${TENANT_ORG}_internal` for `delegated`.
4. **Valkey 8.1 ACLs, Celery Prefix Confinement & 1:1 Env Parity:**
   - Every `${VAR}` interpolated in Compose MUST exist in `.env.example` and vice versa (verified by `stratum-core/tests/validate_specs.py` — zero `:latest`).
   - Dedicated `valkey` (`valkey/valkey:8.1-alpine`, BSD-3-Clause) enforces `user: "999:1000"`, `read_only: true`, `/tmp/users.acl` (`0600`), `user default off`, `user healthcheck on >$VALKEY_HEALTHCHECK_PASSWORD -@all +ping` (strict left-to-right rule order), and prefix-scoped app user (`~${CACHE_PREFIX}* &${CACHE_PREFIX}* -@dangerous -acl -config -module -debug -shutdown -flushall -flushdb -save -bgsave -bgrewriteaof -replicaof -slaveof -keys`). Dedicated `postgres` enforces `scram-sha-256`.
   - Celery/Kombu configures `broker_transport_options={"global_keyprefix": CACHE_PREFIX}`, `result_backend_transport_options={"global_keyprefix": CACHE_PREFIX}`, `worker_enable_remote_control=False`, `worker_send_task_events=False`, and worker flags `--without-gossip --without-mingle --without-heartbeat` so workers run safely inside prefix-scoped ACLs (`~<org>_<svc>:* &<org>_<svc>:*`). Interactive Celery events / Flower remote control require `--profile isolated` (dedicated Valkey / custom ACL).
5. **Runtime Hardening & Uniform Contract:**
   - All `app-*` and `worker-*` run `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, `noexec` `/tmp`, `memswap_limit`, non-root `appuser` (`1000:1000`), and Tini PID 1. Production containers carry immutable `/app/src`.
   - `src/main.py` reads `CACHE_USER` (`REDIS_USERNAME`), `CACHE_PASSWORD` (`REDIS_PASSWORD`), and `CACHE_PREFIX` (`REDIS_PREFIX`), URL-encodes user/password in Celery URIs, disables `/docs`/`/redoc` in production, and sanitizes `/health`.

## Validation Commands
```bash
# Validate all 3 modes + workers + outbound override:
for m in delegated isolated test; do
  docker compose --env-file .env.example --profile "$m" --profile "${m}-worker" config --quiet
done
docker compose --env-file .env.example -f docker-compose.yml -f docker-compose.outbound.yml --profile delegated config --quiet
docker compose --env-file .env.example -f docker-compose.yml -f docker-compose.outbound.yml --profile isolated config --quiet

# Build & run unit tests inside hardened container:
docker compose --env-file .env.example --profile test build app-test
docker run --rm --read-only --tmpfs "/tmp:size=64m,mode=1777,nosuid,nodev,noexec" \
  -v "$PWD:/workspace:ro" -w /workspace -e HOME=/tmp -e PYTHONPATH=/tmp/testdeps:/workspace \
  stratum-python:3.1.0 sh -c "pip install --no-cache-dir --target /tmp/testdeps httpx >/dev/null && python -m unittest discover -s tests -v"
```

## Attribution & Legal
- **Architect, Designer & Project Owner:** Sandra Gabriela Puerto Torres (SGPT) / Isora Cloud Group *(architect and designer; not the code creator)*
- **Code Generation & AI Engineering:** Google Antigravity AI · DeepSeek *(initial v1 code generation)*
- **License:** Apache License, Version 2.0 (Apache-2.0) — see `THIRD-PARTY-NOTICES.md`
- **Version:** 3.1.0
