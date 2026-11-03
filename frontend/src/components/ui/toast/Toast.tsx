import { motion } from "framer-motion";

import { Icon, type IconName } from "@/components/icons";
import type { Toast as ToastType } from "@/store/toastStore";

interface ToastProps {
  toast: ToastType;
  onDismiss: () => void;
}

const TYPE_STYLES: Record<
  ToastType["type"],
  { icon: IconName; border: string; bg: string; iconColor: string }
> = {
  success: {
    icon: "success",
    border: "border-success/40",
    bg: "bg-success-soft",
    iconColor: "text-success",
  },
  error: {
    icon: "error",
    border: "border-danger/40",
    bg: "bg-danger-soft",
    iconColor: "text-danger",
  },
  warning: {
    icon: "warning",
    border: "border-warning/40",
    bg: "bg-warning-soft",
    iconColor: "text-warning",
  },
  info: {
    icon: "info",
    border: "border-accent/40",
    bg: "bg-accent-soft",
    iconColor: "text-accent",
  },
};

export function Toast({ toast, onDismiss }: ToastProps) {
  const styles = TYPE_STYLES[toast.type];

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: -20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -20, scale: 0.95 }}
      transition={{ type: "spring", stiffness: 400, damping: 30 }}
      className={`pointer-events-auto w-full rounded-xl border ${styles.border} ${styles.bg} p-3 backdrop-blur-xl`}
      onClick={onDismiss}
      role="button"
      tabIndex={0}
    >
      <div className="flex items-start gap-3">
        <span
          className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-surface-elevated ${styles.iconColor}`}
        >
          <Icon name={styles.icon} size={14} strokeWidth={2.25} />
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-content-primary">
            {toast.title}
          </p>
          {toast.message && (
            <p className="mt-0.5 text-xs text-content-muted">{toast.message}</p>
          )}
        </div>
        <button
          type="button"
          aria-label="Dismiss"
          className="text-content-faint transition-colors hover:text-content-primary"
          onClick={(e) => {
            e.stopPropagation();
            onDismiss();
          }}
        >
          <Icon name="close" size={14} strokeWidth={2.5} />
        </button>
      </div>
    </motion.div>
  );
}