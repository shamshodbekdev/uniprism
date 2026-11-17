# Security Policy

## Supported versions

UniPrism ships continuously from `main` to production at
[uniprism.site](https://uniprism.site). Only the code on `main` (the
version currently deployed) gets security fixes.

| Version              | Supported |
| -------------------- | --------- |
| `main` (deployed)    | Yes       |
| Older commits / tags | No        |

## Reporting a vulnerability

**Do not open a public issue, discussion or pull request for a security problem.**

Report it privately instead:

1. **Preferred:** open a private advisory through GitHub's
   [Report a vulnerability](https://github.com/shamshodbekdev/uniprism/security/advisories/new)
   form (repository **Security** tab → **Report a vulnerability**).
2. **Alternative:** contact the maintainer,
   [@shamshodbekdev](https://github.com/shamshodbekdev), through GitHub and
   ask for a private channel. Don't include details in the first message.

Please include:

- the affected component (API endpoint, Telegram bot handler, Mini App page, infrastructure);
- steps to reproduce, or a proof of concept;
- the impact you expect (data exposure, privilege escalation, payment bypass, and so on);
- any suggested fix, if you have one.

## What to expect

| Step                        | Target time                          |
| --------------------------- | ------------------------------------ |
| Acknowledgement             | within 3 business days               |
| Initial assessment          | within 7 days                        |
| Fix for critical/high issues | as soon as possible, usually within 14 days |

You'll get updates as the report moves forward. Once a fix is deployed, the
advisory is published, and you'll be credited unless you'd rather stay anonymous.

## Scope

In scope:

- the FastAPI backend (`backend/app`), including authentication, the payment flow and the coin/wallet logic;
- the Telegram bot (`backend/app/bot`);
- the Telegram Mini App and landing page (`frontend/`);
- deployment configuration in this repository (`docker-compose.yml`, `infra/`, `frontend/nginx.conf`).

Out of scope:

- vulnerabilities in third-party services (Telegram, Google Gemini, LiveKit, GitHub) themselves;
- denial-of-service through traffic volume;
- social engineering of maintainers or users;
- reports from automated scanners with no demonstrated impact.

## Safe harbor

Good-faith research that follows this policy is welcome. Please:

- test only against accounts you own;
- don't access, change or delete other users' data;
- don't degrade the production service;
- give us reasonable time to fix the issue before you disclose it publicly.

## Handling secrets

Secrets are never committed. They live in git-ignored files (`backend/.env`,
`.env`, `livekit.yaml`); the committed `*.example` files hold placeholders only.
The `gitleaks` pre-commit hook blocks accidental commits of credentials. If a
secret is ever exposed, it is rotated right away instead of only being removed
from history.
