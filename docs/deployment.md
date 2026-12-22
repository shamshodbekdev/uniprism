# Deployment

Production runs on a single server with Docker Compose, behind a reverse proxy that terminates
TLS. The maintained files are the root [`docker-compose.yml`](../docker-compose.yml) and
[`livekit-compose.yml`](../livekit-compose.yml).

## First-time setup

1. Copy `.env.example` to `.env` and `backend/.env.example` to `backend/.env`, then fill in real values. See [Configuration](../README.md#configuration).
2. Copy `livekit.example.yaml` to `livekit.yaml`. Set the server's public IP and a strong key pair, and put the same pair in `backend/.env` as `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`.
3. Point the reverse proxy at the containers. They bind to localhost: the API on `8001`, the frontend on `3001`. LiveKit signaling is proxied under `/livekit`.
4. Open `7881/tcp` and `7882/udp` for LiveKit media.
5. Run `make deploy` and `make livekit-up`.

## Releasing

| Command | What it does |
| --- | --- |
| `make deploy` | Builds the images, applies migrations, then restarts the API, bot and frontend |
| `make deploy-frontend` | Rebuilds and restarts only the frontend |
| `make prod-migrate` | Applies migrations inside the running API container |
| `make prod-ps`, `make prod-logs` | Container status; API and bot logs |

Before a release that includes a migration, take a database dump. `backups/` is git-ignored:

```bash
docker compose exec -T uniprism-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' \
  | gzip > "backups/uniprism_$(date +%Y%m%d_%H%M%S).sql.gz"
```

## Checking a release

```bash
curl -fsS http://127.0.0.1:8001/api/v1/health/ready   # API and database
curl -fsS http://127.0.0.1:8001/api/v1/health         # database and Redis
```

The second endpoint returns `200` even when a dependency is down, so read `status` in the body: it
should be `ok`, not `degraded`.

## Things to watch

- **No source volume:** new code and data files reach the containers only after a rebuild.
- **Trusted proxies:** keep `--forwarded-allow-ips` limited to the proxy and Docker network. With `*`, clients could spoof their IP and avoid rate limits.
- **LiveKit keys:** after rotating them, restart LiveKit, the API and the bot together.
