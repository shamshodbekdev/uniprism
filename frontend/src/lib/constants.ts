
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
  /** Shop with the Premium / VIP checkout already open. */
  PREMIUM_CHECKOUT: "/shop?plan=premium",
  VIP_CHECKOUT: "/shop?plan=vip",
  VIP: "/vip",
  ESSAY_AUDIT: "/essay-audit",
  MATCH_RATE: "/match-rate",
  QUIZ: "/quiz",
  PROFILE: "/profile",
  SCHOLARSHIPS: "/scholarships",
  ACTIVITIES: "/activities",
  UNISPEAK: "/unispeak",
  UNISPEAK_HISTORY: "/unispeak/history",
  DEADLINES: "/deadlines",
  PORTFOLIO: "/portfolio",
  LIVE_CHAT: "/live-chat",
  SETTINGS: "/settings",
  FRIENDS: "/friends",
  ADD_FRIEND: "/add-friend",
  AI_CHAT: "/ai-chat",
  FACULTY_CONNECT: "/faculty-connect",  // ← YANGI
  SAMPLE_ESSAYS: "/sample-essays",
  REFERRAL: "/referral",
} as const;

/**
 * Coin cost per feature — keep in sync with backend app/core/constants.py.
 * 0 means free: the UI shows "Free" and never blocks on balance.
 */
export const FEATURE_COSTS = {
  ESSAY_AUDIT: 25,
  MATCH_RATE: 15,
  FACULTY_CONNECT: 0,
  SCHOLARSHIP_MATCH: 0,
  EXTRACURRICULAR: 0,
  INTERVIEW: 0,
} as const;

/** "25 coins" for paid features, "Free" for free ones. */
export function costLabel(cost: number): string {
  return cost > 0 ? `${cost} coins` : "Free";
}

/** Toast suffix like " · −25 coins" (empty for free features). */
export function spentSuffix(coinsSpent: number): string {
  return coinsSpent > 0 ? ` · −${coinsSpent} coins` : "";
}

export const COLORS = {
  terracotta: "#C65D3B",
  cream: "#FAF7F2",
  warmDark: "#1A1A1A",
  gold: "#E8A33D",
} as const;
