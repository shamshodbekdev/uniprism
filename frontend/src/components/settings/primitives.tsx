import type { ReactNode } from "react";
import { motion } from "framer-motion";

import { Icon, type IconName } from "@/components/icons";

/* ------------------------------------------------------------------ */
/* Section                                                             */
/* ------------------------------------------------------------------ */

interface SettingsSectionProps {
  icon: IconName;
  title: string;
  description?: string;
  /** Stagger index for the entrance animation. */
  index?: number;
  tone?: "default" | "danger";
  children: ReactNode;
}

export function SettingsSection({
  icon,
  title,
  description,
  index = 0,
  tone = "default",
  children,
}: SettingsSectionProps) {
  const danger = tone === "danger";
  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.05 + index * 0.06, duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
      aria-labelledby={`settings-${title}`}
    >
      <div className="mb-2 flex items-center gap-2 px-1">
        <span
          className={`flex h-6 w-6 items-center justify-center rounded-lg ${
            danger ? "bg-danger-soft text-danger" : "bg-accent-soft text-accent"
          }`}
        >
          <Icon name={icon} size={14} strokeWidth={2} />
        </span>
        <h2
          id={`settings-${title}`}
          className="text-xs font-bold uppercase tracking-wider text-content-muted"
        >
          {title}
        </h2>
      </div>
      <div
        className={`overflow-hidden rounded-2xl border bg-surface-elevated shadow-sm ${
          danger ? "border-danger/25" : "border-border"
        }`}
      >
        {description && (
          <p className="border-b border-border px-4 py-3 text-xs leading-relaxed text-content-muted">
            {description}
          </p>
        )}
        <div className="divide-y divide-border">{children}</div>
      </div>
    </motion.section>
  );
}

/* ------------------------------------------------------------------ */
/* Row                                                                 */
/* ------------------------------------------------------------------ */

type RowTone = "default" | "accent" | "gold" | "danger" | "muted";

const TILE_TONES: Record<RowTone, string> = {
  default: "bg-surface-subtle text-content-primary",
  accent: "bg-accent-soft text-accent",
  gold: "bg-gold-soft text-gold",
  danger: "bg-danger-soft text-danger",
  muted: "bg-surface-subtle text-content-faint",
};

interface SettingsRowProps {
  icon: IconName;
  label: string;
  hint?: ReactNode;
  tone?: RowTone;
  /** Right-hand slot (switch, value, badge…). Defaults to a chevron when clickable. */
  trailing?: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  /** For rows that toggle a switch: exposes them as one accessible control. */
  role?: "switch";
  ariaChecked?: boolean;
}

export function SettingsRow({
  icon,
  label,
  hint,
  tone = "default",
  trailing,
  onClick,
  disabled,
  role,
  ariaChecked,
}: SettingsRowProps) {
  const content = (
    <>
      <span
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${TILE_TONES[tone]}`}
      >
        <Icon name={icon} size={18} strokeWidth={1.75} />
      </span>
      <span className="min-w-0 flex-1">
        <span
          className={`block text-sm font-semibold ${
            tone === "danger" ? "text-danger" : "text-content-primary"
          }`}
        >
          {label}
        </span>
        {hint && <span className="mt-0.5 block text-xs text-content-muted">{hint}</span>}
      </span>
      {trailing ??
        (onClick && (
          <Icon
            name="chevron-right"
            size={18}
            strokeWidth={2}
            className="shrink-0 text-content-faint"
          />
        ))}
    </>
  );

  const base = "flex w-full items-center gap-3 px-4 py-3.5 text-left";

  if (!onClick) {
    return <div className={`${base} ${disabled ? "opacity-60" : ""}`}>{content}</div>;
  }

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      role={role}
      aria-checked={role ? ariaChecked : undefined}
      aria-label={role ? label : undefined}
      className={`${base} transition-colors hover:bg-surface-subtle/60 active:bg-surface-subtle focus-visible:bg-surface-subtle focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60`}
    >
      {content}
    </button>
  );
}

/* ------------------------------------------------------------------ */
/* Switch (visual only — the row is the interactive control)           */
/* ------------------------------------------------------------------ */

export function Switch({ checked, busy }: { checked: boolean; busy?: boolean }) {
  return (
    <span
      aria-hidden
      className={`relative flex h-7 w-12 shrink-0 items-center rounded-full p-0.5 transition-colors duration-200 ${
        checked ? "bg-accent" : "bg-border-strong"
      }`}
    >
      <motion.span
        layout
        transition={{ type: "spring", stiffness: 600, damping: 35 }}
        className={`flex h-6 w-6 items-center justify-center rounded-full bg-white shadow-md ${
          checked ? "ml-auto" : ""
        }`}
      >
        {busy && (
          <span className="h-3 w-3 animate-spin rounded-full border-2 border-accent/30 border-t-accent" />
        )}
      </motion.span>
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Small trailing value                                                */
/* ------------------------------------------------------------------ */

export function RowValue({ children }: { children: ReactNode }) {
  return (
    <span className="shrink-0 rounded-lg bg-surface-subtle px-2 py-1 font-mono text-xs font-medium text-content-muted">
      {children}
    </span>
  );
}
