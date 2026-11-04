import axios, { type AxiosError, type AxiosInstance } from "axios";
import { API_BASE_URL } from "@/lib/constants";
import { telegram } from "@/lib/telegram";

export const api: AxiosInstance = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 60_000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.set("Authorization", `Bearer ${token}`);
  }
  const initData = telegram.getInitData();
  if (initData) {
    config.headers.set("X-Telegram-Init-Data", initData);
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (
    error: AxiosError<{ detail?: string | { msg?: string }[]; message?: string }>,
  ) => {
    const cfg = error.config as (typeof error.config & { _retried?: boolean }) | undefined;
    if (error.response?.status === 401 && cfg && !cfg._retried) {
      cfg._retried = true;
      console.warn("[API] Token expired. Re-authenticating...");
      try {
        // Re-login as the REAL Telegram user (initData is signed by Telegram).
        // dev-login is only used in local development.
        const initData = telegram.getInitData();
        const resp = initData
          ? await fetch(`${API_BASE_URL}/api/v1/auth/telegram`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ init_data: initData }),
            })
          : import.meta.env.DEV
            ? await fetch(`${API_BASE_URL}/api/v1/auth/dev-login`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ telegram_id: 123456 }),
              })
            : null;
        if (resp?.ok) {
          const data = await resp.json();
          localStorage.setItem("access_token", data.access_token);
          cfg.headers.set("Authorization", `Bearer ${data.access_token}`);
          return api.request(cfg);
        }
      } catch (e) {
        console.error("[API] Auto-relogin failed:", e);
      }
    }
    const detail: unknown = error.response?.data?.detail;
    // FastAPI validation errors: detail = [{ msg: "Value error, …" }, …]
    // Structured errors: detail = { message: "…", … }
    const detailText = Array.isArray(detail)
      ? (detail[0] as { msg?: string })?.msg?.replace(/^Value error,\s*/, "")
      : detail && typeof detail === "object"
      ? (detail as { message?: string }).message
      : (detail as string | undefined);
    const message =
      detailText ??
      error.response?.data?.message ??
      error.message ??
      "Unknown error";
    console.error("[API]", message);
    // Keep status + raw detail so callers can branch on them (e.g. 429 cooldown).
    return Promise.reject(
      Object.assign(new Error(message), { status: error.response?.status, detail }),
    );
  },
);

export default api;
