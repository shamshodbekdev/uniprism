import type { Config } from "tailwindcss";

import base from "./tailwind.config";

/**
 * Tailwind config for the landing page only (used via `@config` in
 * src/landing/landing.css). Same theme as the Mini App, but scans only the
 * landing sources, so the landing stylesheet doesn't carry the Mini App's
 * utility classes.
 */
export default {
  ...base,
  content: ["./index.html", "./src/landing/**/*.{ts,tsx}"],
} satisfies Config;
