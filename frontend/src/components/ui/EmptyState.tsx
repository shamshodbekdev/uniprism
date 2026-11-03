import type { ReactNode } from "react";
import { motion } from "framer-motion";

import { Icon, type IconName } from "@/components/icons";

interface EmptyStateProps {
  icon: IconName;
  title: string;
  description?: string;
  action?: ReactNode;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center gap-4 py-12 px-6 text-center"
    >
      <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-surface-subtle text-content-faint">
        <Icon name={icon} size={40} strokeWidth={1.25} />
      </div>

      <div>
        <p className="text-base font-semibold text-content-primary">
          {title}
        </p>
        {description && (
          <p className="mt-1 max-w-xs text-sm text-content-muted">
            {description}
          </p>
        )}
      </div>

      {action && <div className="mt-2">{action}</div>}
    </motion.div>
  );
}