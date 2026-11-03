import { telegram } from "@/lib/telegram";

export type Theme = "light" | "dark" | "system";
export type ResolvedTheme = "light" | "dark";

export const THEME_STORAGE_KEY = "theme";
export const THEMES: readonly Theme[] = ["light", "dark", "system"] as const;

/** Page background per theme — must match --bg-primary in globals.css. */
const SURFACE_COLORS: Record<ResolvedTheme, string> = {
  light: "#FAF7F2",
  dark: "#1A1A1A",
};

const DARK_QUERY = "(prefers-color-scheme: dark)";

export function isTheme(value: unknown): value is Theme {
  return typeof value === "string" && (THEMES as readonly string[]).includes(value);
}

export function readStoredTheme(): Theme {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    return isTheme(saved) ? saved : "system";
  } catch {
    return "system";
  }
}

export function writeStoredTheme(theme: Theme): void {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    /* storage unavailable — theme still applies for this session */
  }
}

export function systemPrefersDark(): boolean {
  return typeof window !== "undefined" && window.matchMedia?.(DARK_QUERY).matches === true;
}

export function resolveTheme(theme: Theme): ResolvedTheme {
  if (theme === "system") return systemPrefersDark() ? "dark" : "light";
  return theme;
}

/** Apply a theme to <html>, the browser chrome and the Telegram WebApp frame. */
export function applyTheme(theme: Theme): ResolvedTheme {
  const resolved = resolveTheme(theme);
  const root = document.documentElement;
  root.classList.toggle("dark", resolved === "dark");
  root.style.colorScheme = resolved;

  const color = SURFACE_COLORS[resolved];
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", color);
  telegram.setHeaderColor(color);
  telegram.setBackgroundColor(color);
  return resolved;
}

/** Subscribe to OS light/dark changes. Returns an unsubscribe function. */
export function onSystemThemeChange(cb: () => void): () => void {
  if (typeof window === "undefined" || !window.matchMedia) return () => {};
  const mq = window.matchMedia(DARK_QUERY);
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
}
