import { useNavigate } from "react-router-dom";

import { APP_NAME } from "@/lib/constants";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { Icon } from "@/components/icons";

interface HeaderProps {
  title?: string;
  showBack?: boolean;
  showSettings?: boolean;
}

export function Header({
  title,
  showBack = false,
  showSettings = false,
}: HeaderProps) {
  const navigate = useNavigate();

  return (
    <header className="safe-top sticky top-0 z-40 border-b border-border bg-surface-primary/80 backdrop-blur-xl">
      <div className="flex h-14 items-center justify-between px-4">
        <div className="flex items-center gap-3">
          {showBack && (
            <button
              type="button"
              onClick={() => navigate(-1)}
              aria-label="Go back"
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface-elevated text-content-primary transition-colors hover:bg-surface-subtle active:scale-95"
            >
              <Icon name="chevron-left" size={20} strokeWidth={2.25} />
            </button>
          )}

          <span className="text-lg font-bold text-content-primary">
            {title ?? (
              <span className="bg-gradient-to-r from-accent to-accent-hover bg-clip-text text-transparent">
                {APP_NAME}
              </span>
            )}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {showSettings && (
            <button
              type="button"
              onClick={() => navigate("/settings")}
              aria-label="Settings"
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface-elevated text-content-primary transition-colors hover:bg-surface-subtle active:scale-95"
            >
              <Icon name="settings" size={18} strokeWidth={1.75} />
            </button>
          )}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
