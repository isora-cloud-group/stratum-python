# Contributing to Stratum-Python

Thank you for contributing to Stratum-Python!

## Architectural Rules
1. **Zero Trust Integration:** No exposed ports (`ports: []`) in Docker Compose.
2. **Persistence Boundary:** Relational database connections must resolve to `stratum-database-nginx`.
3. **Sovereign Cache:** Cache and queues must use the dedicated local `redis` instance (ADR-0003).
4. **Non-Root Execution:** Containers must run as an unprivileged user (`appuser`).
