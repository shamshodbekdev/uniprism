# UniPrism Frontend

The web frontend for [UniPrism](../README.md), built with React 19, TypeScript, Vite, and Tailwind CSS. One Vite build produces two independent pages:

| URL | HTML entry | Source | What it is |
| --- | --- | --- | --- |
| `/` | `index.html` | `src/landing/` | Public landing page (marketing site, SEO, Open Graph) |
| `/app/` | `app/index.html` | `src/main.tsx` | Telegram Mini App; runs in Telegram's WebView and authenticates through `initData` |

The two entries share no runtime state. The landing page does not load the Telegram SDK, the router or React Query, and it ships about 110 kB of gzipped JS.

### Routing between the two

- `nginx.conf` serves `/app/*` from `app/index.html`. Any other unknown path is a deep link from before the Mini App moved (for example `/essay-audit`), so it is redirected to `/app/<path>` with the query string kept.
- `index.html` starts with a tiny inline script. When Telegram opens the site root as a Mini App (the URL hash contains `tgWebAppData`), it forwards to `/app/` with the query and hash intact. Old bot buttons and the BotFather menu URL therefore keep working.
- The backend builds every Mini App link from `TWA_URL`, which must point at `https://<domain>/app`.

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
index.html          Landing page shell (SEO / Open Graph meta, Telegram guard)
app/index.html      Mini App shell
public/             favicon, og-image.png, robots.txt, sitemap.xml, author photos
src/
├── landing/        Landing page: content.ts (all copy) + components/ (one per section)
├── main.tsx        Mini App entry (BrowserRouter basename="/app")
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
npm run dev        # landing: http://localhost:5173/   Mini App: http://localhost:5173/app/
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
