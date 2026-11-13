/**
 * Shared Framer Motion variants for the landing page, so every section
 * enters with the same rhythm and easing.
 */

import type { Variants } from "framer-motion";

const EASE_OUT = [0.22, 1, 0.36, 1] as const;

/** Fade + rise; used for most elements as they scroll into view. */
export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.7, ease: EASE_OUT } },
};

/** Parent variant that reveals its children one after another. */
export const stagger = (gap = 0.08): Variants => ({
  hidden: {},
  visible: { transition: { staggerChildren: gap } },
});

/** Shared whileInView settings: animate once, a bit before fully visible. */
export const inView = {
  initial: "hidden",
  whileInView: "visible",
  viewport: { once: true, margin: "-80px" },
} as const;
