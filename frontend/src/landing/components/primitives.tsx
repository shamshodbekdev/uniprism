/**
 * Small building blocks shared by the landing sections: the page container,
 * the section header, and the "Open in Telegram" call-to-action.
 */

import { m } from "framer-motion";
import type { ReactNode } from "react";

import { LINKS } from "../content";
import { Icon } from "./icons";
import { fadeUp, inView, stagger } from "./motion";

/* ------------------------------------------------------------------ */
/* Section header                                                      */
/* ------------------------------------------------------------------ */

interface SectionHeaderProps {
  eyebrow: string;
  title: ReactNode;
  description?: string;
  /** Use light text on dark sections. */
  inverted?: boolean;
}

export function SectionHeader({ eyebrow, title, description, inverted }: SectionHeaderProps) {
  return (
    <m.div {...inView} variants={stagger(0.1)} className="mx-auto max-w-2xl text-center">
      <m.p
        variants={fadeUp}
        className="text-sm font-semibold uppercase tracking-[0.18em] text-brand-terracotta"
      >
        {eyebrow}
      </m.p>
      <m.h2
        variants={fadeUp}
        className={`mt-4 text-balance font-display text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl ${
          inverted ? "text-brand-cream" : "text-brand-ink"
        }`}
      >
        {title}
      </m.h2>
      {description && (
        <m.p
          variants={fadeUp}
          className={`mt-5 text-pretty text-lg leading-relaxed ${
            inverted ? "text-brand-cream/70" : "text-brand-ink/65"
          }`}
        >
          {description}
        </m.p>
      )}
    </m.div>
  );
}

/* ------------------------------------------------------------------ */
/* Telegram CTA                                                        */
/* ------------------------------------------------------------------ */

interface TelegramButtonProps {
  label?: string;
  size?: "md" | "lg";
  className?: string;
}

/** Primary call-to-action: opens the bot in Telegram. */
export function TelegramButton({
  label = "Open in Telegram",
  size = "lg",
  className = "",
}: TelegramButtonProps) {
  const sizing = size === "lg" ? "h-14 px-7 text-base" : "h-11 px-5 text-sm";
  return (
    <m.a
      href={LINKS.bot}
      target="_blank"
      rel="noopener noreferrer"
      whileHover={{ y: -2 }}
      whileTap={{ scale: 0.97 }}
      className={`group relative inline-flex items-center justify-center gap-2.5 overflow-hidden rounded-full bg-brand-terracotta font-semibold text-white shadow-[0_10px_30px_-10px_rgba(198,93,59,0.7)] transition-colors hover:bg-brand-terracotta-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand-terracotta ${sizing} ${className}`}
    >
      {/* Sheen that sweeps across on hover */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/2 -skew-x-12 bg-white/20 transition-transform duration-700 group-hover:translate-x-[300%]"
      />
      <Icon name="telegram" size={size === "lg" ? 22 : 18} />
      <span>{label}</span>
    </m.a>
  );
}

/** Max-width page container with the 16px mobile gutter. */
export function Container({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`mx-auto w-full max-w-6xl px-4 sm:px-6 lg:px-8 ${className}`}>{children}</div>
  );
}
