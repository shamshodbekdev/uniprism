import WebApp from "@twa-dev/sdk";

/**
 * Telegram WebApp wrapper — safe access to window.Telegram.WebApp.
 */

export interface TelegramUser {
  id: number;
  first_name: string;
  last_name?: string;
  username?: string;
  language_code?: string;
  photo_url?: string;
  is_premium?: boolean;
}

export const telegram = {
  /**
   * Is the app running inside Telegram?
   */
  isAvailable(): boolean {
    return typeof window !== "undefined" && Boolean(window.Telegram?.WebApp);
  },

  /**
   * Initialize the WebApp (call once on mount).
   */
  init(): void {
    if (!this.isAvailable()) return;
    WebApp.ready();
    WebApp.expand();
    WebApp.disableVerticalSwipes?.();
  },

  /**
   * Get the current Telegram user (if any).
   */
  getUser(): TelegramUser | null {
    if (!this.isAvailable()) return null;
    return (WebApp.initDataUnsafe?.user as TelegramUser) ?? null;
  },

  /**
   * Get raw initData string (for backend authentication).
   */
  getInitData(): string {
    if (!this.isAvailable()) return "";
    return WebApp.initData ?? "";
  },

  /**
   * Set header color.
   */
  setHeaderColor(color: string): void {
    if (!this.isAvailable()) return;
    WebApp.setHeaderColor(color as never);
  },

  /**
   * Set background color.
   */
  setBackgroundColor(color: string): void {
    if (!this.isAvailable()) return;
    WebApp.setBackgroundColor(color as never);
  },

  /**
   * Show a native popup.
   */
  showAlert(message: string): void {
    if (!this.isAvailable()) {
      window.alert(message);
      return;
    }
    WebApp.showAlert(message);
  },

  /**
   * Haptic feedback.
   */
  haptic(style: "light" | "medium" | "heavy" = "light"): void {
    if (!this.isAvailable()) return;
    WebApp.HapticFeedback?.impactOccurred(style);
  },

  /**
   * Haptic notification (success / warning / error).
   */
  hapticNotify(type: "success" | "warning" | "error" = "success"): void {
    if (!this.isAvailable()) return;
    WebApp.HapticFeedback?.notificationOccurred(type);
  },

  /**
   * Open a t.me link natively inside Telegram (share sheet, chats, channels).
   * Falls back to a new browser tab outside Telegram.
   */
  openTelegramLink(url: string): void {
    if (this.isAvailable() && typeof WebApp.openTelegramLink === "function") {
      WebApp.openTelegramLink(url);
      return;
    }
    window.open(url, "_blank", "noopener,noreferrer");
  },

  /**
   * Native QR scanner (Bot API 6.4+). Returns false when it isn't available
   * (outside Telegram, or an old client).
   *
   * `onScan` is called for every code the camera sees; return true from it to
   * close the scanner, false to keep scanning (e.g. a code that isn't ours).
   * `onClose` fires once the popup is gone, however it was closed.
   */
  scanQr(text: string, onScan: (data: string) => boolean, onClose?: () => void): boolean {
    if (!this.isAvailable()) return false;
    if (typeof WebApp.showScanQrPopup !== "function" || !WebApp.isVersionAtLeast("6.4")) {
      return false;
    }
    let closed = false;
    const handleClosed = () => {
      if (closed) return;
      closed = true;
      WebApp.offEvent("scanQrPopupClosed", handleClosed);
      onClose?.();
    };
    WebApp.onEvent("scanQrPopupClosed", handleClosed);
    WebApp.showScanQrPopup({ text }, (data) => {
      const done = onScan(data);
      // Some clients don't emit scanQrPopupClosed when the callback closes it.
      if (!done) return;
      handleClosed();
      return true;
    });
    return true;
  },

  /**
   * Close the Mini App (no-op outside Telegram).
   */
  close(): void {
    if (!this.isAvailable()) return;
    WebApp.close();
  },

  /**
   * Launch parameter passed to the Mini App, from (in order):
   * - initDataUnsafe.start_param   (t.me/<bot>/<app>?startapp=… links)
   * - tgWebAppStartParam in the URL query or hash
   * - our own ?ref= / ?start= query (bot "Open UniPrism" button)
   */
  getStartParam(): string | null {
    const fromInit = this.isAvailable()
      ? (WebApp.initDataUnsafe as { start_param?: string } | undefined)?.start_param
      : undefined;
    if (fromInit) return fromInit;
    if (typeof window === "undefined") return null;

    const query = new URLSearchParams(window.location.search);
    const hash = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    return (
      query.get("tgWebAppStartParam") ??
      hash.get("tgWebAppStartParam") ??
      query.get("ref") ??
      query.get("start") ??
      null
    );
  },
};
