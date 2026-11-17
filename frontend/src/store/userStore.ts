import { create } from "zustand";

import type { User } from "@/types";

const STORAGE_KEY = "uniprism-user";

function loadUser(): User | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    // If Zustand-wrapped format: {state: {user: ...}}
    if (parsed?.state?.user) return parsed.state.user;
    // If raw user object
    if (parsed?.telegram_id) return parsed;
    return null;
  } catch {
    return null;
  }
}

function saveUser(user: User | null): void {
  try {
    if (user) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  } catch (e) {
    console.error("[userStore] saveUser failed:", e);
  }
}

interface UserState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  /** Set after DELETE /users/me succeeds — App shows a goodbye screen. */
  accountDeleted: boolean;

  setUser: (user: User) => void;
  clearUser: () => void;
  markAccountDeleted: () => void;
  setLoading: (loading: boolean) => void;
  updateBalance: (delta: number) => void;
}

export const useUserStore = create<UserState>()((set) => ({
  user: loadUser(),
  isAuthenticated: loadUser() !== null,
  isLoading: false,
  accountDeleted: false,

  setUser: (user) => {
    saveUser(user);
    set({ user, isAuthenticated: true, isLoading: false });
  },

  clearUser: () => {
    saveUser(null);
    set({ user: null, isAuthenticated: false, isLoading: false });
  },

  markAccountDeleted: () => {
    saveUser(null);
    set({ user: null, isAuthenticated: false, isLoading: false, accountDeleted: true });
  },

  setLoading: (isLoading) => set({ isLoading }),

  updateBalance: (delta) =>
    set((state) => {
      if (!state.user) return state;
      const newUser = {
        ...state.user,
        coin_balance: state.user.coin_balance + delta,
      };
      saveUser(newUser);
      return { user: newUser };
    }),
}));
