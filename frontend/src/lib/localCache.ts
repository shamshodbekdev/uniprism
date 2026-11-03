import { THEME_STORAGE_KEY } from "@/lib/theme";

/**
 * localStorage keys that survive "Clear cache":
 * - access_token          → keeps the user signed in
 * - uniprism-user         → current session's profile (re-synced on launch)
 * - uniprism-onboarding   → don't replay the intro tour
 * - theme                 → the appearance the user just picked
 */
const PRESERVED_KEYS = new Set([
  "access_token",
  "uniprism-user",
  "uniprism-onboarding",
  THEME_STORAGE_KEY,
]);

export interface CacheStats {
  items: number;
  bytes: number;
}

function safeKeys(): string[] {
  try {
    return Object.keys(localStorage);
  } catch {
    return [];
  }
}

/** Size of everything "Clear cache" would remove. */
export function getClearableCacheStats(): CacheStats {
  let items = 0;
  let bytes = 0;
  for (const key of safeKeys()) {
    if (PRESERVED_KEYS.has(key)) continue;
    items += 1;
    try {
      // UTF-16 → 2 bytes per code unit
      bytes += (key.length + (localStorage.getItem(key)?.length ?? 0)) * 2;
    } catch {
      /* ignore */
    }
  }
  return { items, bytes };
}

/** Remove cached data (chat history, saved deadlines, …) but stay signed in. */
export function clearLocalCache(): CacheStats {
  const stats = getClearableCacheStats();
  for (const key of safeKeys()) {
    if (PRESERVED_KEYS.has(key)) continue;
    try {
      localStorage.removeItem(key);
    } catch {
      /* ignore */
    }
  }
  try {
    sessionStorage.clear();
  } catch {
    /* ignore */
  }
  return stats;
}

/** Wipe everything, including the auth token (used after account deletion). */
export function clearAllLocalData(): void {
  try {
    localStorage.clear();
  } catch {
    /* ignore */
  }
  try {
    sessionStorage.clear();
  } catch {
    /* ignore */
  }
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
