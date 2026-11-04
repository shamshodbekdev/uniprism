<div align="center">

# 🔺 UniPrism

**AI-Driven College Admissions & Scholarship Matcher**

*Telegram Mini App + Bot — turning ambition into admission.*

[![CI](https://github.com/shamshodbekdev/uniprism/actions/workflows/ci.yml/badge.svg)](https://github.com/shamshodbekdev/uniprism/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](#license)

**🌐 Live:** [uniprism.hosfer.com](https://uniprism.hosfer.com)
**🤖 Bot:** [@shamshodbek_coder_bot](https://t.me/shamshodbek_coder_bot)

</div>

---

## 📖 Overview

**UniPrism** is a Telegram-native platform that helps students from Uzbekistan (and beyond) maximize their chances of admission to top universities worldwide. It combines a Telegram Bot for engagement with a Telegram Mini App (TWA) for rich interaction.

### ✨ What's Inside

- 🧪 **Faculty Connect** — find real professors, get AI-drafted cold emails
- 📝 **Essay Audit** — structured Common App feedback (4 dimensions)
- 🎯 **Match Assessment** — 0-100 profile strength + category
- 🎓 **Scholarship Matcher** — 50+ curated grants worldwide
- 🎤 **Interview Simulator** — practice answers with STAR feedback
- 🚀 **Extracurricular Architect** — 3 actionable project ideas
- 💬 **UniPrism AI Chat** — 24/7 admissions Q&A (guardrails)
- ⚡ **Flash Quiz** — daily SAT challenges with coin rewards
- 🪙 **Coin Economy** — gamified transactions & referrals
- 🧭 **Live Chat** — connect with other applicants

---

## 🏗 Architecture
┌──────────────────────────────────────────────────┐
│ Telegram Users │
│ (Bot + Mini App / WebApp) │
└──────────────────┬───────────────────────────────┘
│
┌──────────┴──────────┐
│ │
┌───────▼────────┐ ┌───────▼────────┐
│ FastAPI │ │ Aiogram Bot │
│ (Python 3.14) │ │ (long-polling)│
└───────┬────────┘ └───────┬────────┘
│ │
├──────────┬──────────┤
│ │ │
┌───────▼──────┐ ┌─▼──────┐ ┌─▼──────────┐
│ PostgreSQL │ │ Redis │ │ Gemini AI │
│ (async) │ │ (cache)│ │ + OpenAlex │
└──────────────┘ └────────┘ └────────────┘
│
┌──────▼──────┐
│ React 19 │
│ + Vite 6 │
└─────────────┘

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.14, FastAPI, Aiogram 3.x |
| **Database** | PostgreSQL 16, SQLAlchemy 2.x (async), Alembic |
| **Cache** | Redis (Memurai on Windows) |
| **Frontend** | React 19, Vite 6, TypeScript 5.7, Tailwind CSS 3 |
| **State** | Zustand, TanStack Query |
| **AI** | Google Gemini (`gemini-3.5-flash-lite`) + OpenAlex API |
| **Bot** | Telegram Bot API |
| **Payments** | Click, Payme |
| **Deploy** | Docker, Docker Compose, Nginx, VPS |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.14+
- Node.js 20+
- PostgreSQL 16+
- Redis (or Memurai on Windows)
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- Google Gemini API Key ([ai.google.dev](https://ai.google.dev))

### Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # Windows: .venv\Scripts\Activate.ps1

pip install -e ".[dev]"

cp .env.example .env
# edit .env with your keys (POSTGRES_PASSWORD, TELEGRAM_BOT_TOKEN, GEMINI_API_KEY)

alembic upgrade head
uvicorn app.main:app --reload
Backend runs at http://localhost:8000. Docs: http://localhost:8000/docs

Frontend Setup
bash
cd frontend
npm install
cp .env.example .env
npm run dev
Frontend runs at http://localhost:5173.

Bot Setup
bash
cd backend
source .venv/Scripts/activate
python -m app.bot.main
Bot connects to Telegram via long-polling.

🔧 Environment Variables
Backend (.env)
Variable	Description
APP_ENV	development / staging / production
POSTGRES_*	Database credentials
REDIS_*	Redis connection
TELEGRAM_BOT_TOKEN	From @BotFather
JWT_SECRET_KEY	Random 32+ char string
GEMINI_API_KEY	Google AI Studio
GEMINI_MODEL	gemini-3.5-flash-lite (recommended)
CLICK_* / PAYME_*	Payment credentials
Frontend (.env)
Variable	Description
VITE_API_BASE_URL	Backend URL (default: http://localhost:8000)
VITE_TELEGRAM_BOT_USERNAME	Bot username without @
📡 API Endpoints
24 endpoints — see /docs for full OpenAPI.

Method	Path	Description
POST	/api/v1/auth/telegram	Telegram login (initData HMAC)
POST	/api/v1/auth/dev-login	Dev login (blocked in prod)
GET/PATCH	/api/v1/users/me	Current user
GET	/api/v1/wallet	Balance + summary
GET	/api/v1/wallet/transactions	Transaction list
GET	/api/v1/referral	Referral stats + link
POST	/api/v1/referral/apply	Apply referral code
POST/GET	/api/v1/leads	B2B leads
GET	/api/v1/quiz/daily	Daily SAT question
POST	/api/v1/quiz/submit	Submit answer (+2 coins)
GET	/api/v1/quiz/leaderboard	Top scores
POST	/api/v1/essay/audit	AI Essay Audit (50 coins)
GET	/api/v1/essay/history	Past audits
POST	/api/v1/match/assess	AI Match Assessment (30 coins)
POST	/api/v1/scholarship/match	AI Scholarship Matcher (20 coins)
POST	/api/v1/faculty/search	AI Faculty Connect (30 coins)
POST	/api/v1/interview/evaluate	AI Interview Feedback (10 coins)
GET	/api/v1/interview/questions	Question bank
POST	/api/v1/extracurricular/design	AI Project Ideas (15 coins)
POST	/api/v1/chat/message	UniPrism AI Chat (free)
GET	/api/v1/health	Health check
💰 Coin Economy
Action	Cost / Reward
Essay Audit	−50
Match Assessment	−30
Faculty Connect	−30
Scholarship Matcher	−20
Extracurricular Architect	−15
Interview Evaluation	−10
Referral bonus	+25
Flash Quiz win	+2
Daily streak (7+ days)	+1/day
Coin packages: 10 / 50 / 100 coins (Click / Payme).

🧪 Testing
bash
cd backend
pytest -v --cov=app --cov-report=term-missing
22 unit tests — auth, wallet, referral, leads, quiz, essay, match.

CI: GitHub Actions runs on every push (lint + test + coverage).

📁 Project Structure
text
uniprism/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # 24 routes
│   │   ├── bot/                # Aiogram handlers
│   │   ├── core/               # config, security, logging, rate_limit
│   │   ├── data/               # scholarships, interview_questions
│   │   ├── db/                 # session, redis
│   │   ├── integrations/
│   │   │   ├── gemini/         # client + prompts
│   │   │   └── openalex/       # client
│   │   ├── models/             # 7 SQLAlchemy models
│   │   ├── repositories/       # DB layer
│   │   ├── schemas/            # Pydantic v2
│   │   └── services/           # business logic
│   ├── alembic/                # 2 migrations
│   └── tests/                  # 22 tests
├── frontend/
│   └── src/
│       ├── pages/              # 20+ pages
│       ├── components/         # UI + 60+ icons
│       ├── services/           # API clients
│       ├── store/              # Zustand
│       └── hooks/              # useTelegram, useUser
├── docs/
└── .github/workflows/ci.yml
🌍 Deployment
VPS: CloudLinux + CyberPanel + Nginx + SSL

Frontend: /home/uniprism.hosfer.com/public_html/

Backend: systemd service uniprism-api.service

Bot: systemd service uniprism-bot.service

Domain: uniprism.hosfer.com (Let's Encrypt)

CI/CD: GitHub Actions → auto-deploy on push to main.

🗺 Roadmap
☑ Faza 1 — Skeleton + DB (7 tables, migrations)
☑ Faza 2 — 16 Core APIs, 22 tests, CI
☑ Faza 3 — 8 AI modules (Essay, Match, Faculty, Scholarship, Interview, Extracurricular, Chat, Bot)
□ Faza 4 — Bot deep-link + WebApp auth flow
□ Faza 5 — Payment (Click / Payme)
□ Faza 6 — Quiz polish + Live Chat (WebSocket)
□ Faza 7 — Admin panel + Analytics
□ Faza 8 — Full VPS deploy + monitoring
□ Faza 9 — E2E tests + Lighthouse optimization
□ Faza 10 — Data collection (Top 1000 universities)
🤝 Contributing
See CONTRIBUTING.md (coming soon).

📄 License
Proprietary — © 2026 Shamshodbek Developer. All rights reserved.

Contact for commercial licensing: shamshodbekdev@gmail.com

📬 Contact
Author: Shamshodbek Developer

GitHub: @shamshodbekdev

Email: shamshodbekdev@gmail.com

Telegram: @shamshodbekdev

<div align="center">
Built with ❤️ for students who dare to dream big.

⭐ Star this repo if you find it useful!

</div> ```