import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./app/index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      /* ============================================================
         COLORS — Semantic design tokens
         ============================================================ */
      colors: {
        // Fixed brand palette (landing page). The Mini App uses the
        // theme-aware semantic tokens below instead.
        brand: {
          cream: "#FAF7F2",
          sand: "#F0EBE3",
          terracotta: "#C65D3B",
          "terracotta-dark": "#A84B2E",
          gold: "#E8A33D",
          ink: "#1A1A1A",
        },

        // Surfaces
        surface: {
          primary: "rgb(var(--bg-primary) / <alpha-value>)",
          elevated: "rgb(var(--bg-elevated) / <alpha-value>)",
          subtle: "rgb(var(--bg-subtle) / <alpha-value>)",
          inverse: "rgb(var(--bg-inverse) / <alpha-value>)",
        },

        // Text
        content: {
          primary: "rgb(var(--text-primary) / <alpha-value>)",
          muted: "rgb(var(--text-muted) / <alpha-value>)",
          faint: "rgb(var(--text-faint) / <alpha-value>)",
          inverse: "rgb(var(--text-inverse) / <alpha-value>)",
        },

        // Accent (terracotta)
        accent: {
          DEFAULT: "rgb(var(--accent) / <alpha-value>)",
          hover: "rgb(var(--accent-hover) / <alpha-value>)",
          soft: "rgb(var(--accent-soft) / <alpha-value>)",
          contrast: "rgb(var(--accent-contrast) / <alpha-value>)",
        },

        // Semantic
        success: {
          DEFAULT: "rgb(var(--success) / <alpha-value>)",
          soft: "rgb(var(--success-soft) / <alpha-value>)",
        },
        warning: {
          DEFAULT: "rgb(var(--warning) / <alpha-value>)",
          soft: "rgb(var(--warning-soft) / <alpha-value>)",
        },
        danger: {
          DEFAULT: "rgb(var(--danger) / <alpha-value>)",
          soft: "rgb(var(--danger-soft) / <alpha-value>)",
        },
        gold: {
          DEFAULT: "rgb(var(--gold) / <alpha-value>)",
          soft: "rgb(var(--gold-soft) / <alpha-value>)",
        },

        // Border
        border: {
          DEFAULT: "rgb(var(--border) / <alpha-value>)",
          strong: "rgb(var(--border-strong) / <alpha-value>)",
          focus: "rgb(var(--border-focus) / <alpha-value>)",
        },
      },

      /* ============================================================
         TYPOGRAPHY
         ============================================================ */
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
        display: ["Fraunces", "Georgia", "serif"],
        // Landing page display face
        sora: ["Sora", "Inter", "system-ui", "sans-serif"],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
        xs: ["0.75rem", { lineHeight: "1rem" }],
        sm: ["0.875rem", { lineHeight: "1.25rem" }],
        base: ["1rem", { lineHeight: "1.5rem" }],
        lg: ["1.125rem", { lineHeight: "1.75rem" }],
        xl: ["1.25rem", { lineHeight: "1.75rem" }],
        "2xl": ["1.5rem", { lineHeight: "2rem" }],
        "3xl": ["1.875rem", { lineHeight: "2.25rem" }],
        "4xl": ["2.25rem", { lineHeight: "2.5rem" }],
        "5xl": ["3rem", { lineHeight: "1" }],
      },
      letterSpacing: {
        tighter: "-0.03em",
        tight: "-0.02em",
        normal: "0",
        wide: "0.02em",
        wider: "0.05em",
        widest: "0.1em",
      },

      /* ============================================================
         SPACING — uses Tailwind default (4px base)
         ============================================================ */

      /* ============================================================
         BORDER RADIUS
         ============================================================ */
      borderRadius: {
        sm: "0.5rem",
        DEFAULT: "0.75rem",
        md: "0.75rem",
        lg: "1rem",
        xl: "1.25rem",
        "2xl": "1.5rem",
        "3xl": "2rem",
      },

      /* ============================================================
         SHADOWS
         ============================================================ */
      boxShadow: {
        sm: "0 1px 2px 0 rgb(0 0 0 / 0.05)",
        DEFAULT:
          "0 4px 6px -1px rgb(0 0 0 / 0.07), 0 2px 4px -2px rgb(0 0 0 / 0.06)",
        md: "0 4px 6px -1px rgb(0 0 0 / 0.07), 0 2px 4px -2px rgb(0 0 0 / 0.06)",
        lg: "0 10px 15px -3px rgb(0 0 0 / 0.08), 0 4px 6px -4px rgb(0 0 0 / 0.05)",
        xl: "0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.05)",
        accent: "0 4px 16px rgb(var(--accent) / 0.25)",
        "accent-lg": "0 8px 24px rgb(var(--accent) / 0.35)",
        "inner-sm": "inset 0 1px 2px 0 rgb(0 0 0 / 0.05)",
      },

      /* ============================================================
         BACKGROUNDS
         ============================================================ */
      backgroundImage: {
        "accent-gradient":
          "linear-gradient(135deg, rgb(var(--accent)) 0%, rgb(var(--accent-hover)) 100%)",
        "accent-gradient-reverse":
          "linear-gradient(135deg, rgb(var(--accent-hover)) 0%, rgb(var(--accent)) 100%)",
        "success-gradient":
          "linear-gradient(135deg, rgb(var(--success)) 0%, #22C55E 100%)",
        "gold-gradient":
          "linear-gradient(135deg, rgb(var(--gold)) 0%, #F59E0B 100%)",
        shimmer:
          "linear-gradient(90deg, transparent, rgb(var(--text-faint) / 0.1), transparent)",
      },

      /* ============================================================
         ANIMATIONS
         ============================================================ */
      animation: {
        "fade-in": "fadeIn 0.3s var(--ease-out)",
        "fade-in-up": "fadeInUp 0.35s var(--ease-out)",
        "scale-in": "scaleIn 0.2s var(--ease-spring)",
        "slide-up": "slideUp 0.3s var(--ease-out)",
        "slide-down": "slideDown 0.3s var(--ease-out)",
        shimmer: "shimmer 2s linear infinite",
        "spin-slow": "spin 2s linear infinite",
        "pulse-soft": "pulseSoft 2s var(--ease-in-out) infinite",
        "bounce-soft": "bounceSoft 1.5s var(--ease-in-out) infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        fadeInUp: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        scaleIn: {
          "0%": { opacity: "0", transform: "scale(0.95)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
        slideUp: {
          "0%": { transform: "translateY(100%)" },
          "100%": { transform: "translateY(0)" },
        },
        slideDown: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.7" },
        },
        bounceSoft: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-4px)" },
        },
      },

      /* ============================================================
         TRANSITIONS
         ============================================================ */
      transitionTimingFunction: {
        "out-expo": "cubic-bezier(0.16, 1, 0.3, 1)",
        spring: "cubic-bezier(0.34, 1.56, 0.64, 1)",
      },

      /* ============================================================
         Z-INDEX
         ============================================================ */
      zIndex: {
        base: "0",
        dropdown: "10",
        sticky: "20",
        header: "30",
        drawer: "40",
        modal: "50",
        toast: "60",
      },
    },
  },
  plugins: [],
} satisfies Config;
