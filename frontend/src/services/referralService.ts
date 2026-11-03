import api from "./api";
import type { ApplyReferralResponse, ReferralStats } from "@/types/referral";

export const REFERRAL_CODE_RE = /^ref_\d{1,20}$/;

export const referralService = {
  getStats: () => api.get<ReferralStats>("/referral").then((r) => r.data),

  apply: (referralCode: string) =>
    api
      .post<ApplyReferralResponse>("/referral/apply", { referral_code: referralCode })
      .then((r) => r.data),

  /** Telegram's native "share to chat" sheet for a link. */
  shareUrl: (link: string, text: string) =>
    `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${encodeURIComponent(text)}`,
};

/** Clipboard write with a fallback for webviews that block the async API. */
export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* fall through to legacy path */
  }
  try {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  } catch {
    return false;
  }
}
