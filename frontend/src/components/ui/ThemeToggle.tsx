import { motion, AnimatePresence } from "framer-motion";

import { useTheme } from "@/hooks/useTheme";
import { Icon } from "@/components/icons";

export function ThemeToggle() {
  const { resolved, toggle } = useTheme();
  const isDark = resolved === "dark";

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={`Switch to ${isDark ? "light" : "dark"} mode`}
      className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface-elevated text-content-primary transition-colors hover:bg-surface-subtle active:scale-95"
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.span
          key={resolved}
          initial={{ rotate: -90, opacity: 0, scale: 0.6 }}
          animate={{ rotate: 0, opacity: 1, scale: 1 }}
          exit={{ rotate: 90, opacity: 0, scale: 0.6 }}
          transition={{ duration: 0.2 }}
          className="flex"
        >
          <Icon name={isDark ? "sun" : "moon"} size={18} strokeWidth={1.75} />
        </motion.span>
      </AnimatePresence>
    </button>
  );
}
