# UniPrism Infrastructure

This directory holds Docker Compose stacks for UniPrism.

> **The maintained production deployment is the root [`docker-compose.yml`](../docker-compose.yml)**,
> together with [`livekit-compose.yml`](../livekit-compose.yml). See the
> [root README](../README.md#deployment). The stacks here serve as a development convenience and
> a production template.

## Files

| File | Purpose |
| --- | --- |
| `docker-compose.yml` | **Development stack** with hot reload: Postgres, Redis, backend (`uvicorn --reload`, source bind-mounted, migrations on start), and frontend (Vite dev server) |
| `docker-compose.prod.yml` | **Production template**: immutable images, no exposed DB/Redis ports, password-protected Redis, multiple uvicorn workers, Nginx on ports 80/443 |
| `nginx/nginx.conf` | Reverse-proxy config for the production template (placeholder, must be filled in before use) |
| `scripts/init-db.sql` | Optional SQL run on first Postgres start (currently empty) |

## Development stack

```bash
cp ../.env.example ../.env     # this stack reads the root .env
cd infra
docker compose up -d --build
docker compose logs -f backend
```

| Service | Address |
| --- | --- |
| Backend | <http://localhost:8000> (`/docs` enabled) |
| Frontend | <http://localhost:5173> |
| PostgreSQL | `localhost:5432` |
| Redis | `localhost:6379` |

The Makefile shortcuts `make dev-up`, `make dev-down` and `make dev-logs` target this stack. Production uses the `make prod-*` and `make deploy` targets, which run against the root compose file.

## Known gaps

The production template is not used in production yet and has these gaps:

- It has no Telegram bot service. Add one with `command: python -m app.bot.main`, as in the root compose file.
- `nginx/nginx.conf` is empty. It needs `/`, `/api/` and `/livekit/` locations plus TLS certificates under `nginx/certs/`.
- It does not include LiveKit. Run [`livekit-compose.yml`](../livekit-compose.yml) alongside it.
