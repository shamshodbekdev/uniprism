import { useEffect, useRef } from "react";

import { telegram } from "@/lib/telegram";
import { REFERRAL_CODE_RE, referralService } from "@/services/referralService";
import { useToastStore } from "@/store/toastStore";
import { useUserStore } from "@/store/userStore";

/**
 * Read once at module load: the router may rewrite the URL (and drop the
 * query string) before auth finishes.
 */
const LAUNCH_PARAM = telegram.getStartParam()?.trim() ?? null;

const HANDLED_KEY = "uniprism-referral-handled";

function wasHandled(code: string): boolean {
  try {
    return localStorage.getItem(HANDLED_KEY) === code;
  } catch {
    return false;
  }
}

function markHandled(code: string): void {
  try {
    localStorage.setItem(HANDLED_KEY, code);
  } catch {
    /* storage unavailable — worst case the toast shows again next launch */
  }
}

function isRetryable(message: string): boolean {
  return /network|timeout|too many requests/i.test(message);
}

/**
 * Detects `ref_<id>` launch params (start / startapp / ?ref=) and applies the
 * referral code once the user is authenticated. Each code is processed at most
 * once per device; the backend is idempotent on top of that.
 */
export function useReferralCapture(isReady: boolean) {
  const user = useUserStore((s) => s.user);
  const showToast = useToastStore((s) => s.show);
  const started = useRef(false);

  useEffect(() => {
    if (!isReady || !user || started.current) return;
    const code = LAUNCH_PARAM;
    if (!code || !REFERRAL_CODE_RE.test(code) || wasHandled(code)) return;
    started.current = true;

    if (code === `ref_${user.telegram_id}`) {
      markHandled(code);
      showToast({
        type: "info",
        title: "That's your own invite link",
        message: "Share it with friends to earn coins for every friend who joins.",
        duration: 5000,
      });
      return;
    }

    referralService
      .apply(code)
      .then((res) => {
        markHandled(code);
        telegram.hapticNotify("success");
        showToast({
          type: "success",
          title: "Referral code applied successfully!",
          message:
            res.status === "completed"
              ? `+${res.reward_amount} coins sent to ${res.inviter_name} for inviting you.`
              : `${res.inviter_name} gets +${res.reward_amount} coins once you join ${res.channel_username}.`,
          duration: 5000,
        });
      })
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : "Something went wrong";
        if (isRetryable(message)) {
          // Try again on the next launch.
          started.current = false;
          return;
        }
        markHandled(code);
        showToast({ type: "warning", title: "Referral not applied", message, duration: 5000 });
      });
  }, [isReady, user, showToast]);
}
