import api from "./api";
import { telegram } from "@/lib/telegram";
import type { AuthResponse, User } from "@/types";

/**
 * Authenticate with the backend using Telegram initData.
 * In dev (browser), falls back to a mock user from /auth/dev-login.
 */
export async function login(): Promise<AuthResponse> {
  const initData = telegram.getInitData();

  // DEV fallback: no Telegram initData -> use dev-login
  if (!initData) {
    if (import.meta.env.DEV) {
      console.warn("[DEV] No Telegram initData — using /auth/dev-login");
      const { data } = await api.post<AuthResponse>("/auth/dev-login", {
        telegram_id: 123456,
      });
      localStorage.setItem("access_token", data.access_token);
      return data;
    }
    throw new Error("Telegram initData is not available");
  }

  const { data } = await api.post<AuthResponse>("/auth/telegram", {
    init_data: initData,
  });

  localStorage.setItem("access_token", data.access_token);
  return data;
}

/**
 * Fetch the current user profile.
 */
export async function getMe(): Promise<User> {
  const { data } = await api.get<User>("/users/me");
  return data;
}
