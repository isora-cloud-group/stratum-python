# Changelog — Stratum-Python

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-10-27
### Added
- Initial release of the Stratum Python workload boilerplate.
- Python 3.12-slim multi-stage Dockerfile with Gunicorn and Uvicorn.
- Sovereign local Redis 7 integration for tenant caching and Celery task queues.
- Split-Horizon database routing to PostgreSQL via Stratum Core.
- Comprehensive step-by-step user manual in `docs/MANUAL_DE_USO.md`.
- CI/CD workflow for Docker Compose syntax validation.
- Standard governance, security, and AI rules (`CLAUDE.md`, `.cursorrules`).
