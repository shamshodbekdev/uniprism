# UniPrism Backend

FastAPI REST API and aiogram Telegram bot for [UniPrism](../README.md). One codebase runs as two processes, the **API** and the **bot**, which share models, services, PostgreSQL, and Redis.

## Stack

| Concern | Choice |
| --- | --- |
| Web framework | FastAPI, Pydantic v2, uvicorn |
| Bot | aiogram 3 (long polling) |
| Database | PostgreSQL 16 · SQLAlchemy 2 async · asyncpg · Alembic |
| Cache / locks | Redis 7 |
| AI | Google Gemini via `google-genai` (structured JSON output, retries, model fallback) |
| External data | OpenAlex (professors & papers), Telegram Bot API |
| Tooling | Ruff, mypy (strict), pytest + pytest-asyncio |

## Layout

```
app/
├── main.py              FastAPI app factory, middleware, lifespan (DB + Redis)
├── api/v1/
│   ├── router.py        Mounts every endpoint module under /api/v1
│   ├── deps.py          DB session, CurrentUser and admin dependencies
│   └── endpoints/       Thin HTTP layer, one module per domain
├── services/            Business logic (essay, match, scholarship, referral, …)
├── repositories/        All SQL lives here
├── models/              SQLAlchemy ORM models
├── schemas/             Pydantic request/response models
├── core/                config, security (initData + JWT), rate_limit, redis_lock, logging
├── integrations/        gemini/ (client + prompts), openalex/, telegram/
├── bot/                 main.py, middlewares, broadcast, handlers/ (start, commands, admin /panel), keyboards/
├── data/                Curated datasets (scholarships, QS rankings) + seed/ scripts
└── workers/             Reserved for background jobs
```

**Conventions:**

- Endpoints validate input, resolve dependencies, and call a service, and contain no business rules.
- Services own the rules. One example: `referral_service` enforces identical anti-fraud logic whether a referral arrives through the API or the bot.
- Repositories own the queries. Nothing outside `repositories/` builds SQL.
- AI calls always pass a system prompt and a JSON schema, and the response is validated before use.

## API Surface

All routes are prefixed with `/api/v1`. When `APP_ENV=development`, interactive docs are available at `/docs`.

| Prefix | Purpose |
| --- | --- |
| `/health` | Liveness (`/live`) and readiness (`/ready`) probes |
| `/auth` | Telegram `initData` login (issues access + refresh tokens), dev-login (development only) |
| `/users` | Current user profile, settings update, account deletion |
| `/wallet` | Balance and transaction history |
| `/payment`, `/upload` | Coin purchase requests, receipt upload, admin approve/reject |
| `/referral` | Referral stats and applying a referral code |
| `/quiz` | Flash Quiz question, answer submission, cooldown state |
| `/essay`, `/match`, `/scholarship`, `/faculty`, `/extracurricular`, `/interview`, `/chat` | AI features |
| `/scholarship/universities` | University explorer (search, country filter, pagination) |
| `/sample-essays` | Sample essay library |
| `/live-chat` | LiveKit access token |
| `/social` | Profiles, ratings, friends, conversations, unread counts |
| `/leads` | Lead capture |

## Local Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env          # fill in secrets
alembic upgrade head
uvicorn app.main:app --reload --port 8000   # API
python -m app.bot.main                       # bot (separate terminal)
```

Requires PostgreSQL 16 and Redis 7. The quickest way to get both is to run
`docker compose up -d uniprism-db uniprism-redis` from the repository root (ports `5433` / `6380`).

### Seed data

```bash
python -m app.data.seed.seed_universities     # 1,002 QS-ranked universities
python -m app.data.seed.seed_quiz_questions   # Flash Quiz bank
python -m app.data.seed.seed_sample_essays    # sample essay library
```

### Migrations

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
alembic heads        # should print exactly one head
```

Always take a `pg_dump` backup before applying a migration to production.

## Testing & Linting

```bash
pytest -v                       # unit tests
pytest --cov=app                # with coverage
ruff check . && ruff format --check .
mypy app
```

Tests use an HTTPX async client with FastAPI dependency overrides. Each test gets its own
database session, which is rolled back afterwards, and Redis behaviour is exercised against an
in-memory fake. Point `POSTGRES_*` at a disposable database when running the suite.

## Configuration

Settings are loaded by `app/core/config.py` (`pydantic-settings`) from environment variables or `.env`.
See [`.env.example`](.env.example) for the full list and the [root README](../README.md#configuration)
for what each group does.
