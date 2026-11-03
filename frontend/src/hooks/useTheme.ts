import { useEffect } from "react";

import { applyTheme, onSystemThemeChange } from "@/lib/theme";
import { useThemeStore } from "@/store/themeStore";

/**
 * Mount ONCE (in App) to keep <html class="dark"> in sync with the store.
 * Components that only need to read/change the theme should use
 * `useThemeStore` directly.
 */
export function useThemeSync(): void {
  const theme = useThemeStore((s) => s.theme);
  const syncSystem = useThemeStore((s) => s.syncSystem);

  useEffect(() => {
    applyTheme(theme);
    if (theme !== "system") return;
    return onSystemThemeChange(() => {
      applyTheme("system");
      syncSystem();
    });
  }, [theme, syncSystem]);
}

/** Read the current theme + quick toggle. */
export function useTheme() {
  const theme = useThemeStore((s) => s.theme);
  const resolved = useThemeStore((s) => s.resolved);
  const toggle = useThemeStore((s) => s.toggle);
  const setTheme = useThemeStore((s) => s.setTheme);
  return { theme, resolved, toggle, setTheme };
}
