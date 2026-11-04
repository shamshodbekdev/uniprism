# Contributing to UniPrism

Thanks for helping improve UniPrism. This guide covers the workflow and the standards every change is expected to meet.

## Workflow

1. **Branch from `main`** using a descriptive name: `feat/quiz-leaderboard`, `fix/referral-cap`, `docs/api-reference`.
2. **Make focused changes.** Each pull request should address one feature or fix.
3. **Run the checks locally** (see below) before pushing.
4. **Open a pull request** against `main` using the [PR template](.github/PULL_REQUEST_TEMPLATE.md). CI must be green before merging.
5. **Prefer squash-merging** to keep `main` history readable. Never force-push to `main`.

## Development setup

See the [root README](README.md#getting-started), plus the [backend](backend/README.md) and
[frontend](frontend/README.md) guides. Install the git hooks once:

```bash
pip install pre-commit
pre-commit install
```

The hooks run Ruff, mypy, file hygiene checks, private-key detection, and gitleaks secret scanning.

## Commit messages

Commits follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <summary>

feat(quiz): add weekly leaderboard
fix(referral): pay reward only after channel join
docs(readme): document LiveKit setup
```

Allowed types are `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `style`, `chore`, and `ci`.

## Checks before pushing

```bash
# Backend
cd backend
ruff check . && ruff format --check .
mypy app
pytest -v

# Frontend
cd frontend
npm run lint
npm run type-check
npm run build
```

## Code standards

**Backend:**

- Keep the layering: endpoints → services → repositories → models. Business rules belong in services, and SQL belongs in repositories.
- Type everything (mypy runs in strict mode) and use Pydantic schemas for every request and response.
- Add tests for new behaviour, especially anything that moves coins, grants rewards, or touches auth.
- Make reward and payment state changes atomic, using a Redis lock or a conditional `UPDATE`.
- Apply `rate_limit(...)` to endpoints that are expensive (AI calls) or abusable.

**Frontend:**

- Use the typed clients in `src/services/` instead of calling `fetch` directly from pages.
- Use design tokens from `src/styles/design-tokens.css`, and respect Telegram light/dark themes.
- Keep pages lazy-loaded through the router.

**Database:**

- Every schema change ships with an Alembic migration, and `alembic heads` must show exactly one head.
- Back up production (`pg_dump`) before applying migrations.

## Security

- Never commit secrets, `.env` files, or database dumps (they are git-ignored, and gitleaks will block most leaks).
- Report vulnerabilities privately to the maintainer rather than in a public issue or PR.

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
