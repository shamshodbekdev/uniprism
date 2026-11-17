/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string;
  readonly VITE_TELEGRAM_BOT_USERNAME: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

interface Window {
  Telegram?: {
    WebApp?: {
      initData: string;
      initDataUnsafe: {
        user?: {
          id: number;
          first_name: string;
          last_name?: string;
          username?: string;
          language_code?: string;
          photo_url?: string;
          is_premium?: boolean;
        };
      };
      ready: () => void;
      expand: () => void;
      close: () => void;
      setHeaderColor: (color: string) => void;
      setBackgroundColor: (color: string) => void;
      showAlert: (message: string) => void;
      disableVerticalSwipes?: () => void;
      HapticFeedback?: {
        impactOccurred: (style: "light" | "medium" | "heavy") => void;
      };
    };
  };
}
