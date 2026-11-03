
export const APP_NAME = "UniPrism";
export const APP_VERSION = "1.0.0";
export const APP_BUILD = "2026.11";

export const SUPPORT_TELEGRAM_USERNAME = "uniprism_support";
export const SUPPORT_TELEGRAM_URL = `https://t.me/${SUPPORT_TELEGRAM_USERNAME}`;
export const CHANNEL_TELEGRAM_URL = "https://t.me/uni_prism";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export const TELEGRAM_BOT_USERNAME =
  import.meta.env.VITE_TELEGRAM_BOT_USERNAME ?? "UniPrismBot";

export const ROUTES = {
  HOME: "/",
  WALLET: "/wallet",
  SHOP: "/shop",
  ESSAY_AUDIT: "/essay-audit",
  MATCH_RATE: "/match-rate",
  QUIZ: "/quiz",
  PROFILE: "/profile",
  SCHOLARSHIPS: "/scholarships",
  ACTIVITIES: "/activities",
  INTERVIEW: "/interview",
  DEADLINES: "/deadlines",
  PORTFOLIO: "/portfolio",
  LIVE_CHAT: "/live-chat",
  SETTINGS: "/settings",
  FRIENDS: "/friends",
  AI_CHAT: "/ai-chat",
  FACULTY_CONNECT: "/faculty-connect",  // ← YANGI
  SAMPLE_ESSAYS: "/sample-essays",
  REFERRAL: "/referral",
} as const;

export const COLORS = {
  terracotta: "#C65D3B",
  cream: "#FAF7F2",
  warmDark: "#1A1A1A",
  gold: "#E8A33D",
} as const;