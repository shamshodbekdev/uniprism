import { create } from "zustand";

import {
  readStoredTheme,
  resolveTheme,
  writeStoredTheme,
  type ResolvedTheme,
  type Theme,
} from "@/lib/theme";

export type { Theme, ResolvedTheme };

interface ThemeState {
  /** The user's choice. */
  theme: Theme;
  /** What is actually on screen ("system" resolved against the OS). */
  resolved: ResolvedTheme;
  setTheme: (theme: Theme) => void;
  /** Header quick-toggle: flips whatever is currently visible. */
  toggle: () => void;
  /** Re-resolve after an OS change while on "system". */
  syncSystem: () => void;
}

const initial = readStoredTheme();

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: initial,
  resolved: resolveTheme(initial),

  setTheme: (theme) => {
    writeStoredTheme(theme);
    set({ theme, resolved: resolveTheme(theme) });
  },

  toggle: () => {
    get().setTheme(get().resolved === "dark" ? "light" : "dark");
  },

  syncSystem: () => {
    const { theme } = get();
    if (theme === "system") set({ resolved: resolveTheme("system") });
  },
}));
