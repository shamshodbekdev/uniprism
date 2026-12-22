# Changelog

## [Unreleased]

### Added
- **UniSpeak**: live voice practice with an AI examiner for IELTS, CEFR, visa and university interviews, plus Daily Talk lessons. Sessions end with a scored report and are saved to the history
- CEFR speaking scored out of 75 points, with a question bank taken from real multilevel tests
- Bilingual Daily Talk teacher that explains in Uzbek, with a lesson summary in the report
- **Premium** (40,000 UZS) and **VIP** (75,000 UZS) plans for 30 days, bought through the receipt flow. Both give unlimited UniSpeak sessions; VIP adds the Personal Mentor, exclusive materials and 1-on-1 support
- `/premium` bot command, and plan details in the admin statistics and user card
- "How did you find us?" survey during onboarding, with a breakdown in `/panel` statistics
- API, database, architecture and deployment guides in `docs/`

### Changed
- UniSpeak replaces the Speaking Practice and Interview Prep pages
- User lookups that skip the transaction and lead collections now raise if those are accessed, instead of returning empty lists

### Fixed
- Payment review timestamps are stored correctly when a request is reviewed through the API

## [1.2.0] - 2026-11-14

### Changed
- Landing page redesigned from scratch: Sora display type, 3D hero phone with real app screens, bento feature grid with custom duotone icons, interactive "Inside the app" showcase, animated how-it-works connectors, count-up stats, student stories, animated FAQ and a new footer
- Landing sections below the hero load as a separate chunk; the landing stylesheet only contains landing classes

## [1.1.0] - 2026-11-14

### Added
- Public landing page at the site root (`/`): hero, features, how it works, stats, FAQ, SEO, Open Graph image and favicon

### Changed
- Telegram Mini App moved to `/app`. Legacy deep links and Telegram launches on the root redirect there automatically. `TWA_URL` must now end in `/app`

## [1.0.0] - 2026-11-06

### Added
- LiveKit Video Chat
- Post-call ratings
- Friends & DM
- Telegram avatars
- Premium Referral system
- Flash Quiz (200 questions)
- Admin Panel (inline buttons)
- Faculty Connect optimization
- Interview endpoints authentication

### Changed
- Match Rate: 15 coins
- Essay Audit: 25 coins
- All other features: Free
