import { useEffect } from "react";

import { AppRouter } from "@/router";
import { Onboarding } from "@/components/onboarding/Onboarding";
import { Toaster } from "@/components/ui/toast";
import { useTelegram } from "@/hooks/useTelegram";
import { useReferralCapture } from "@/hooks/useReferralCapture";
import { useThemeSync } from "@/hooks/useTheme";
import { useOnboardingStore } from "@/store/onboardingStore";
import { useUserStore } from "@/store/userStore";
import { LoadingScreen } from "@/components/layout/LoadingScreen";
import { AccountDeletedScreen } from "@/components/settings/AccountDeletedScreen";

export default function App() {
  const { isReady } = useTelegram();
  useReferralCapture(isReady);
  useThemeSync();

  const hasCompletedOnboarding = useOnboardingStore((s) => s.hasCompleted);
  const setUser = useUserStore((s) => s.setUser);
  const accountDeleted = useUserStore((s) => s.accountDeleted);

  useEffect(() => {
    document.body.style.overscrollBehavior = "none";
  }, []);

  // Auth tugagach, agar localStorage'da user bo'lsa va store bo'sh bo'lsa -> majburiy yuklaymiz
  useEffect(() => {
    if (isReady) {
      const stored = localStorage.getItem("uniprism-user");
      if (stored) {
        try {
          const parsed = JSON.parse(stored);
          // Agar xotira noto'g'ri formatda bo'lsa (eski persist'dan qolgan bo'lsa)
          const userObj = parsed?.state?.user ? parsed.state.user : parsed;
          
          if (userObj?.telegram_id) {
            setUser(userObj);
          }
        } catch (e) {
          console.error("User hydrate error:", e);
        }
      }
    }
  }, [isReady, setUser]);

  if (accountDeleted) {
    return <AccountDeletedScreen />;
  }

  if (!isReady) {
    return <LoadingScreen message="Authenticating..." />;
  }

  if (!hasCompletedOnboarding) {
    return (
      <>
        <Onboarding />
        <Toaster />
      </>
    );
  }

  return (
    <>
      <AppRouter />
      <Toaster />
    </>
  );
}