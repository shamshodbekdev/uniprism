import { useEffect, useState } from "react";
import { telegram } from "@/lib/telegram";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";

export function useTelegram() {
  const [isReady, setIsReady] = useState(false);
  const setUser = useUserStore((s) => s.setUser);
  const setLoading = useUserStore((s) => s.setLoading);
  const showToast = useToastStore((s) => s.show);

  useEffect(() => {
    let cancelled = false;

    async function authenticate() {
      try {
        setLoading(true);
        const initData = telegram.getInitData();

        if (!initData && import.meta.env.DEV) {
          const resp = await fetch(
            `${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/v1/auth/dev-login`,
            {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ telegram_id: 123456 }),
            },
          );
          if (!resp.ok) throw new Error(`dev-login failed: ${resp.status}`);
          const data = await resp.json();
          
          localStorage.setItem("access_token", data.access_token);
          setUser(data.user);
          setIsReady(true);
          return;
        }

        if (!initData) throw new Error("Open via Telegram.");

        const resp = await fetch(
          `${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/v1/auth/telegram`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ init_data: initData }),
          },
        );
        if (!resp.ok) throw new Error(`Telegram login failed: ${resp.status}`);
        const data = await resp.json();
        
        localStorage.setItem("access_token", data.access_token);
        setUser(data.user);
        setIsReady(true);
      } catch (err) {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : "Auth failed";
        showToast({ type: "error", title: "Login failed", message });
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    authenticate();
    return () => { cancelled = true; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { isReady };
}
