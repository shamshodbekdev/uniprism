# UniPrism Frontend

The Telegram Mini App for [UniPrism](../README.md), built with React 19, TypeScript, Vite, and Tailwind CSS. It runs inside Telegram's WebView and authenticates through Telegram `initData`.

## Stack

| Concern | Choice |
| --- | --- |
| UI | React 19, TypeScript 5.7, Tailwind CSS 3, Framer Motion |
| Build | Vite 6 (manual vendor chunks, ES2022 target) |
| Routing | React Router 7 with lazy-loaded pages |
| State | Zustand (client state), TanStack Query (server state) |
| HTTP | Axios client with a JWT interceptor (`src/services/api.ts`) |
| Telegram | `@twa-dev/sdk` for theme, haptics, and `initData` |
| Video | `livekit-client` + `@livekit/components-react` |

## Layout

```
src/
├── pages/          Route-level screens (Quiz, LiveChat, EssayAudit, Scholarships, …)
├── components/     ui/ (kit + toasts), layout/ (AppShell), settings/, onboarding/, social/, icons/
├── services/       Typed API clients, one per backend domain
├── store/          Zustand stores (user, theme, toast, onboarding, rating)
├── hooks/          useTelegram, useUser, useTheme, usePolling, useReferralCapture, …
├── lib/            Constants, formatting, Telegram helpers, local cache
├── data/           Static curated content (deadlines, universities, copy)
├── router/         Route table
├── styles/         Design tokens (CSS variables) and globals
└── types/          Shared TypeScript types
```

The `@/` path alias points to `src/`.

## Development

```bash
npm install
npm run dev        # http://localhost:5173
```

The dev server proxies `/api` to `VITE_API_BASE_URL` (default `http://localhost:8000`). Outside
Telegram there is no `initData`, so use the backend's development-only `POST /api/v1/auth/dev-login`
to get a token.

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Backend origin |
| `VITE_TELEGRAM_BOT_USERNAME` | Bot username used to build referral links |

## Scripts

| Command | What it does |
| --- | --- |
| `npm run dev` | Vite dev server with HMR |
| `npm run build` | Production build into `dist/` |
| `npm run preview` | Serve the production build locally |
| `npm run lint` / `lint:fix` | ESLint (zero warnings allowed) |
| `npm run format` / `format:check` | Prettier with the Tailwind class-sorting plugin |
| `npm run type-check` | `tsc --noEmit` |

## Production Build

The [`Dockerfile`](Dockerfile) is a two-stage build. Node 20 compiles the app with
`VITE_API_BASE_URL` passed in as a build argument, and `nginx:alpine` then serves `dist/` using
[`nginx.conf`](nginx.conf), which provides an SPA fallback, `index.html` that is never cached, and
long-lived caching for hashed assets.

```bash
docker build --build-arg VITE_API_BASE_URL=https://your-domain -t uniprism-frontend .
```
