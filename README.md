<div align="center">

# UniPrism

### The Ultimate Admission & Networking Platform for Students

An AI-powered Telegram Mini App that helps students plan, prepare for, and win admission
to universities worldwide, and meet other students on the same path.

[![CI](https://github.com/shamshodbekdev/uniprism/actions/workflows/ci.yml/badge.svg)](https://github.com/shamshodbekdev/uniprism/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![LiveKit](https://img.shields.io/badge/LiveKit-WebRTC-FF6352?logo=webrtc&logoColor=white)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-FAB040?logo=pre-commit&logoColor=white)](.pre-commit-config.yaml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Conventional Commits](https://img.shields.io/badge/Conventional_Commits-1.0.0-FE5196?logo=conventionalcommits&logoColor=white)](https://www.conventionalcommits.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Website](https://uniprism.site) · [Telegram bot](https://t.me/UniPrismBot) · [Channel](https://t.me/uni_prism)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Getting Started](#getting-started)
- [Deployment](#deployment)
- [Configuration](#configuration)
- [Testing & Quality](#testing--quality)
- [Security](#security)
- [Project Structure](#project-structure)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

Applying to universities abroad is expensive, confusing, and lonely, especially for students
outside the traditional counseling ecosystem. **UniPrism** puts an admissions toolkit inside
Telegram, where students already spend their time:

- **AI tools** built on Google Gemini audit essays, assess profile strength, rank
  scholarships, plan extracurriculars, and run mock interviews. Every tool returns
  structured JSON, which is validated with a schema before it reaches the user.
- **Research data** covers 1,002 QS-ranked universities, a curated scholarship database, and real
  professors sourced from the open [OpenAlex](https://openalex.org) catalog.
- **Community features** include live video rooms, friends, direct messages, and peer ratings.
- **Engagement mechanics** include a coin economy, a daily Flash Quiz, and a fraud-resistant referral program.

The product ships as a **Telegram Mini App** (React) plus a **Telegram bot** (aiogram), both
backed by a single **FastAPI** service. The interface is bilingual (Uzbek / English).

---

## Features

### AI Admissions Suite

| Feature | What it does | Cost |
| --- | --- | --- |
| **Essay Audit** | Structured, rubric-style feedback on application essays; results are saved to the user's history. | 25 coins |
| **Match Assessment** | Evaluates profile strength against target universities. Explicitly framed as a strength assessment, not an admission probability. | 15 coins |
| **Scholarship Matcher** | Pre-filters a curated scholarship database by level and country eligibility, then has Gemini rank the top candidates with reasons. | Free |
| **Faculty Connect** | Finds professors working on a topic via OpenAlex, summarizes their latest paper, and drafts a personalized cold email. | Free |
| **Extracurricular Architect** | Generates a tailored extracurricular activity plan. | Free |
| **UniSpeak** | Live voice practice with an AI examiner: IELTS, CEFR, visa and university interviews, and Daily Talk lessons with help in Uzbek. Each session ends with a scored report. | 5 sessions a day free; unlimited with Premium or VIP |
| **AI Admissions Chat** | Conversational assistant with topic guardrails that refuses off-topic requests before they reach the model. | Free |

### Research & Planning

- **University Explorer**: 1,002 QS-ranked universities with search and filters, and full profiles (images, details).
- **Sample Essays**: a library of successful essays, filterable by category and university.
- **Deadlines & Portfolio**: curated application-deadline tracker and portfolio views.

### Community

- **Study Together**: video rooms for up to 4 people, with friend invites, powered by a self-hosted **LiveKit** SFU. The backend authenticates the user and mints a short-lived, room-scoped LiveKit access token, and all media flows through the SFU.
- **Friends & Direct Messages**: friend requests, a conversation list, message threads, read receipts, and unread counters.
- **Public Profiles & Ratings**: view other students' profiles and rate live-chat partners from 1 to 5, with a running average shown on each profile.

### Engagement & Economy

- **Flash Quiz**: a 200-question bank. The first correct answer wins, enforced by an atomic Redis lock, so each question has exactly one winner. A server-side 24-hour cooldown applies.
- **Referral Program**: invite links (`t.me/UniPrismBot?start=ref_<id>`) with anti-fraud rules: no self-referrals, no A→B→A loops, new accounts only, and a reward paid only after the invitee joins the official channel (verified via the Bot API). A daily per-inviter cap applies, and an atomic state transition guarantees the reward is paid exactly once.
- **Wallet & Shop**: a coin balance with a full transaction ledger. Coin packages are purchased by uploading a payment receipt, which an admin approves or rejects from the bot.
- **Premium & VIP**: 30-day plans (40,000 and 75,000 UZS) bought with the same receipt flow. Premium gives unlimited UniSpeak sessions and priority scoring; VIP adds a Personal Mentor, exclusive materials and 1-on-1 support.
- **Settings**: profile and preference management, plus self-service account deletion.

### Telegram Bot

- `/start`: onboarding with a mandatory channel subscription check and referral deep-link binding.
- `/profile`, `/wallet`, `/invite`, `/live_chat`: shortcuts that open the matching Mini App screen (`/invite` also shows a shareable referral link).
- `/premium`: compare the Premium and VIP plans and open the checkout.
- `/redeem <CODE>`: redeem a promo code for coins.
- `/help`: usage guide.
- `/panel` (admins only, inline keyboard throughout):
  - **Statistics**: users (total, new, active today/this week, banned), coins issued and in wallets, payments and revenue, referrals, promo codes, universities.
  - **Payments**: a pending-receipt queue (photo or PDF) with Approve / Reject. Approving credits coins under a row lock, so a payment can't be credited twice. Rejecting asks for a preset or custom reason. The user is notified either way, and admins get an alert with Approve / Reject buttons the moment a receipt is submitted.
  - **Users**: search by ID, @username or name; profile card; add/remove coins; ban/unban (enforced in the bot and the API); direct message.
  - **Broadcast**: send any message to all users after a confirmation step, with an optional "Open UniPrism" button, live progress and a stop button.
  - **Promo codes**: create (coins, usage limit, random or custom code), deactivate, delete.
  - **Settings**: maintenance mode (the bot shows a notice and the API returns 503 for everyone except admins) and the bot version.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2 (async) + asyncpg, Alembic, structlog, tenacity |
| **Bot** | aiogram 3 |
| **AI & Data** | Google Gemini (`google-genai` SDK, structured JSON output, retries + model fallback), OpenAlex API |
| **Frontend** | React 19, TypeScript 5.7, Vite 6, Tailwind CSS 3, TanStack Query, Zustand, Framer Motion, React Router 7, `@twa-dev/sdk` |
| **Real-time** | LiveKit (`livekit-client`, `@livekit/components-react`), self-hosted LiveKit server |
| **Data stores** | PostgreSQL 16, Redis 7 (rate limiting, atomic locks, cache) |
| **Infrastructure** | Docker, Docker Compose, Nginx (static frontend), TLS-terminating reverse proxy |
| **Quality** | Ruff, mypy (strict), pytest + pytest-asyncio, ESLint, Prettier, pre-commit (incl. gitleaks), GitHub Actions |

---

## Architecture

```
                        ┌──────────────────────────────┐
                        │           Telegram            │
                        │  Mini App (WebView) · Chats   │
                        └───────┬───────────────┬──────┘
                       HTTPS    │               │  Bot API (long polling)
                                ▼               ▼
┌──────────────────────────────────────┐   ┌───────────────────────┐
│     TLS reverse proxy (host)         │   │   Bot · aiogram 3     │
│  /        → frontend  (Nginx, SPA)   │   │ /start /redeem /panel │
│  /api/v1  → api       (FastAPI)      │   └──────────┬────────────┘
│  /livekit → LiveKit signaling (WSS)  │              │
└──────┬───────────────┬───────────────┘              │
       │               │                              │
       ▼               ▼                              │
┌────────────┐  ┌──────────────────────────────┐      │
│  Frontend  │  │        API · FastAPI          │      │
│  React 19  │  │ endpoints → services → repos  │      │
│  (static)  │  │ JWT auth · rate limits        │      │
└────────────┘  └──┬──────────┬──────────┬─────┘      │
                   │          │          │            │
                   ▼          ▼          ▼            ▼
            ┌───────────┐ ┌────────┐ ┌──────────────────────┐
            │PostgreSQL │ │ Redis  │ │ External services    │
            │    16     │ │   7    │ │ Gemini · OpenAlex ·  │
            └───────────┘ └────────┘ │ Telegram Bot API     │
                  ▲           ▲      └──────────────────────┘
                  └───────────┴──── shared by API and Bot

    Browser ◄──── WebRTC media (UDP 7882 / TCP 7881) ────► LiveKit SFU
```

**Request flow:**

1. Telegram opens the Mini App and passes signed `initData`.
2. The frontend sends it to `POST /api/v1/auth/telegram`. The API verifies the HMAC-SHA256 signature and its age, then issues a JWT access/refresh pair.
3. Subsequent calls carry the JWT. Endpoints stay thin and delegate business rules to **services**, and **repositories** own all SQL.
4. AI features call Gemini with a system prompt plus a JSON schema, validate the response with Pydantic, persist the result, and debit coins.
5. For live video, the API mints a LiveKit token, and the browser then connects directly to the LiveKit SFU.

The backend follows a layered layout (`api` → `services` → `repositories` → `models`), with
integrations (Gemini, OpenAlex, Telegram) isolated behind small client modules.

---

## Getting Started

### Prerequisites

- **Docker** 24+ with the Compose plugin (recommended), or
- **Python** 3.12+, **Node.js** 20+, **PostgreSQL** 16, **Redis** 7 for a manual setup
- A Telegram bot token from [@BotFather](https://t.me/BotFather) and a [Gemini API key](https://aistudio.google.com/)

### 1. Clone and configure

```bash
git clone git@github.com:shamshodbekdev/uniprism.git
cd uniprism
cp backend/.env.example backend/.env
# Edit backend/.env: set APP_SECRET_KEY, JWT_SECRET_KEY, POSTGRES_PASSWORD,
# TELEGRAM_BOT_TOKEN, GEMINI_API_KEY (see "Configuration" below)
```

### 2a. Run everything with Docker (recommended)

```bash
docker compose up -d --build                      # db, redis, api, bot, frontend
docker compose exec uniprism-api alembic upgrade head

# Optional seed data
docker compose exec uniprism-api python -m app.data.seed.seed_universities
docker compose exec uniprism-api python -m app.data.seed.seed_quiz_questions
docker compose exec uniprism-api python -m app.data.seed.seed_sample_essays
```

| Service | Local address |
| --- | --- |
| API | <http://127.0.0.1:8001> (interactive docs at `/docs` when `APP_ENV=development`) |
| Frontend | <http://127.0.0.1:3001> |
| PostgreSQL | `127.0.0.1:5433` |
| Redis | `127.0.0.1:6380` |

For live video, also start the LiveKit server:

```bash
docker compose -f livekit-compose.yml up -d
```

### 2b. Run services manually

```bash
# Backend API
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Telegram bot (separate terminal)
python -m app.bot.main

# Frontend (separate terminal)
cd frontend
npm install
npm run dev            # http://localhost:5173, proxies /api to the backend
```

The `Makefile` wraps the common tasks: `make install`, `make dev`, `make dev-up`, `make check`,
`make format`, `make migrate`, `make deploy`. Run `make help` to list them all.

> **Tip:** outside Telegram there is no `initData`. With `APP_ENV=development`, use
> `POST /api/v1/auth/dev-login` to obtain a JWT for a local test user. This endpoint returns
> `403` in any other environment.

---

## Deployment

Production runs as Docker containers on a single VPS behind a TLS-terminating reverse proxy.

```bash
git pull
docker compose up -d --build uniprism-api uniprism-bot uniprism-frontend
docker compose exec uniprism-api alembic upgrade head
docker compose -f livekit-compose.yml up -d
```

Deployment notes:

- **Back up before migrating.** Take a dump with `pg_dump` before every schema change. Dumps live in `backups/`, which is git-ignored.
- **Rebuild for code and data changes.** The backend image has no source volume, so new code or data files (e.g. JSON under `app/data/`) only exist after a rebuild.
- **Bind ports to localhost.** Containers bind to `127.0.0.1` only, and the host proxy is the sole public entry point.
- **Restrict trusted proxies.** uvicorn runs with `--proxy-headers` and an explicit `--forwarded-allow-ips` allow-list, so client IPs used for rate limiting cannot be spoofed via `X-Forwarded-For`.
- **Open the LiveKit ports.** LiveKit needs public ports `7881/tcp` and `7882/udp` for media, and its signaling port is proxied under `/livekit`.

[`infra/`](infra/README.md) additionally holds a hot-reload development stack and a
production template.

---

## Configuration

All configuration is read from environment variables (`backend/.env`) via `pydantic-settings`.
Key variables:

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `development` enables `/docs` and dev-login; anything else disables them |
| `APP_SECRET_KEY`, `JWT_SECRET_KEY` | Signing secrets; must be strong and unique |
| `POSTGRES_*`, `REDIS_*` | Database and cache connection |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME` | Bot credentials (also used to verify Mini App `initData`) |
| `TELEGRAM_CHANNEL_USERNAME`, `TELEGRAM_CHANNEL_URL` | Channel required for onboarding and referral rewards |
| `ADMIN_IDS` | Comma-separated Telegram IDs allowed to use `/panel` |
| `TWA_URL`, `TWA_INIT_DATA_MAX_AGE` | Mini App URL (`https://<domain>/app`; the site root is the landing page) and max accepted age of `initData` (seconds) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Google Gemini access |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_PUBLIC_URL` | LiveKit token signing and client URL |
| `CORS_ORIGINS` | Comma-separated allowed origins |

Frontend build-time variables: `VITE_API_BASE_URL`, `VITE_TELEGRAM_BOT_USERNAME`.

---

## Testing & Quality

```bash
make check        # everything CI runs: lint, type-check, tests
make test         # backend tests only
make test-cov     # backend tests with a coverage report
make pre-commit   # all pre-commit hooks against the whole tree
```

Or run the tools directly:

```bash
cd backend
pytest -v
ruff check . && ruff format --check .
mypy app

cd ../frontend
npm run lint
npm run type-check
npm run build
```

- **Backend tests** use `pytest-asyncio` with an HTTPX test client and FastAPI dependency overrides. Each test runs in its own database session that is rolled back afterwards, and Redis-dependent logic (quiz locks, rate limits) is exercised against an in-memory fake.
- **The test suite covers** auth, security primitives, the wallet, referrals, the Flash Quiz, rate limiting, user settings, leads, sample essays, and health checks.

### CI/CD

GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on every push and pull request to `main`:

| Job | Steps |
| --- | --- |
| **Backend** | Ruff lint, Ruff format check, mypy (advisory until the strict-typing migration lands), Alembic migrations, and pytest with coverage against real PostgreSQL 16 and Redis 7 service containers; coverage is uploaded to Codecov |
| **Frontend** | `npm ci`, ESLint, TypeScript type check, production build |

Locally, [pre-commit](.pre-commit-config.yaml) (`make hooks`) runs Ruff lint and format, ESLint on
staged frontend files, whitespace/EOL/BOM fixers, YAML/TOML/JSON validation, private-key
detection, and **gitleaks** secret scanning before each commit.

---

## Security

| Area | Measure |
| --- | --- |
| **Authentication** | Telegram Mini App `initData` verified with HMAC-SHA256 and a max-age check, followed by short-lived JWT access tokens (60 min) and refresh tokens (30 days) |
| **Rate limiting** | Redis-backed per-user / per-IP limits on sensitive endpoints, e.g. auth 10/min, AI chat 20/min, quiz 5/min, direct messages 30/min, account deletion 3/min |
| **Race conditions** | Atomic Redis locks (Flash Quiz winners) and conditional SQL updates (referral payouts) prevent double rewards |
| **Anti-fraud** | Referral rules reject self-referrals and loops, accept only new accounts, require verified channel membership, and apply a daily reward cap |
| **AI safety** | Topic guardrails ahead of the chat model; structured, schema-validated model output |
| **Exposure** | OpenAPI docs and dev-login exist only in development; containers bind to localhost; proxy headers are trusted only from known networks |
| **Secrets** | Secrets are supplied only through environment variables; `.env` files and database dumps are git-ignored, and gitleaks runs in pre-commit |
| **Resilience** | Telegram API calls fail closed, and the rate limiter fails open if Redis is unavailable so outages don't lock users out |

Found a vulnerability? Report it privately as described in [SECURITY.md](SECURITY.md). Please don't open a public issue.

---

## Project Structure

```
uniprism/
├── backend/                  FastAPI API + aiogram bot (one codebase, two processes)
│   ├── app/
│   │   ├── api/v1/           Routers and endpoint modules (auth, quiz, social, …)
│   │   ├── bot/              Telegram bot: handlers, keyboards, entrypoint
│   │   ├── core/             Config, security, rate limiting, Redis locks, logging
│   │   ├── db/               Async SQLAlchemy engine/session, Redis client
│   │   ├── models/           SQLAlchemy ORM models
│   │   ├── schemas/          Pydantic request/response models
│   │   ├── repositories/     Data-access layer
│   │   ├── services/         Business logic (essay, match, referral, …)
│   │   ├── integrations/     Gemini (+ prompts), OpenAlex, Telegram clients
│   │   └── data/             Curated datasets and seed scripts
│   ├── alembic/              Database migrations
│   └── tests/                Pytest suite
├── frontend/                 Landing page (/) + Telegram Mini App (/app), React + Vite + Tailwind
│   └── src/
│       ├── pages/            Route-level screens
│       ├── components/       UI kit, layout, settings, onboarding
│       ├── services/         Typed API clients
│       ├── store/            Zustand stores
│       ├── hooks/            Telegram, theme, polling, user hooks
│       └── data/             Static curated content
├── docs/                     API, database, architecture and deployment guides
├── infra/                    Alternative compose stacks (dev / prod)
├── .github/workflows/        CI pipeline
├── docker-compose.yml        Production service definitions
├── livekit-compose.yml       Self-hosted LiveKit server
└── Makefile                  Developer shortcuts
```

Documentation: [API reference](docs/api.md) · [database schema](docs/database.md) · [architecture](docs/architecture.md) · [deployment](docs/deployment.md)

Module-level guides: [backend](backend/README.md) · [frontend](frontend/README.md) · [infra](infra/README.md)

---

## Roadmap

These items are planned or in progress, and are listed honestly so the current scope is clear:

- [ ] **Automated payments**: Click and Payme integration (configuration is in place; purchases currently use manual receipt approval)
- [ ] **Background workers**: scheduled jobs such as deadline reminders and referral re-checks (`app/workers` is reserved for this)
- [ ] **Study room matching**: topic- or interest-based rooms
- [ ] **TURN for LiveKit**: relay media for users on restrictive networks
- [ ] **Strict typing**: clear the remaining mypy errors and make the check blocking in CI
- [ ] **Token refresh endpoint**: refresh tokens are issued at login, but no endpoint exchanges them yet
- [ ] **Frontend tests**: component and end-to-end (Playwright) coverage
- [ ] **Data-driven Deadlines & Portfolio**: move from static curated data to the API
- [ ] **Architecture decision records**

---

## Contributing

Contributions follow a simple branch → PR → CI flow. See [CONTRIBUTING.md](CONTRIBUTING.md) for
setup, commit conventions, and the review checklist.

---

## License

Released under the [MIT License](LICENSE). Copyright © 2026 Shamshodbek Developer.

## Daily Log — December 14, 2026

- Refined UniSpeak AI persona system (bilingual A1-C2 support).
- Added 3-tier subscription: Free, Premium (40k UZS), VIP (75k UZS).
- Added "How did you find us?" survey for Instagram/marketing analysis.
- Verified CEFR 75-point scoring and real question bank.

<div align="center">
<sub>Built for students who aim high.</sub>
</div>
