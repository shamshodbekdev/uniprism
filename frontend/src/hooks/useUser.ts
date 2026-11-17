import { useUserStore } from "@/store/userStore";

/**
 * Simple user hook — auth handled by useTelegram in App.tsx.
 */
export function useUser() {
  const user = useUserStore((s) => s.user);
  const isAuthenticated = useUserStore((s) => s.isAuthenticated);
  const isLoading = useUserStore((s) => s.isLoading);

  return { user, isAuthenticated, isLoading };
}
