import { m } from "framer-motion";
import type { ReactNode } from "react";

import { Icon } from "./icons";
import { fadeUp, stagger } from "./motion";
import { Container, TelegramButton } from "./primitives";

const TRUST_POINTS = ["1,002 QS-ranked universities", "89 countries", "Free to start"];

export function Hero() {
  return (
    <section id="top" className="relative overflow-hidden pb-20 pt-32 sm:pb-28 sm:pt-40">
      <HeroBackdrop />

      <Container className="relative grid items-center gap-16 lg:grid-cols-[1.1fr_0.9fr] lg:gap-12">
        {/* Copy */}
        <m.div
          initial="hidden"
          animate="visible"
          variants={stagger(0.12)}
          className="text-center lg:text-left"
        >
          <m.span
            variants={fadeUp}
            className="inline-flex items-center gap-2 rounded-full border border-brand-terracotta/20 bg-white/70 px-4 py-1.5 text-sm font-medium text-brand-ink/80 backdrop-blur"
          >
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand-terracotta opacity-60" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-brand-terracotta" />
            </span>
            Your admissions companion in Telegram
          </m.span>

          <m.h1
            variants={fadeUp}
            className="mt-7 text-balance font-display text-5xl font-semibold leading-[1.02] tracking-tight text-brand-ink sm:text-6xl lg:text-7xl"
          >
            Your Gateway to{" "}
            <span className="relative whitespace-nowrap italic text-brand-terracotta">
              Top Universities
              <Underline />
            </span>
          </m.h1>

          <m.p
            variants={fadeUp}
            className="mx-auto mt-7 max-w-xl text-pretty text-lg leading-relaxed text-brand-ink/65 sm:text-xl lg:mx-0"
          >
            Find scholarships, get AI feedback on your essays, see your real admission chances and
            study with friends. Everything a student applying abroad needs, right inside Telegram.
          </m.p>

          <m.div
            variants={fadeUp}
            className="mt-10 flex flex-col items-center gap-4 sm:flex-row sm:justify-center lg:justify-start"
          >
            <TelegramButton />
            <a
              href="#features"
              className="group inline-flex h-14 items-center gap-2 px-4 font-semibold text-brand-ink"
            >
              Explore features
              <Icon
                name="arrowRight"
                size={18}
                className="transition-transform group-hover:translate-x-1"
              />
            </a>
          </m.div>

          <m.ul
            variants={fadeUp}
            className="mt-10 flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm text-brand-ink/60 lg:justify-start"
          >
            {TRUST_POINTS.map((point) => (
              <li key={point} className="inline-flex items-center gap-1.5">
                <Icon name="check" size={16} className="text-brand-terracotta" strokeWidth={2.5} />
                {point}
              </li>
            ))}
          </m.ul>
        </m.div>

        {/* Product preview */}
        <PhonePreview />
      </Container>
    </section>
  );
}

/** Hand-drawn style underline that draws itself under the accent words. */
function Underline() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 300 12"
      preserveAspectRatio="none"
      className="absolute -bottom-2 left-0 h-3 w-full text-brand-gold"
    >
      <m.path
        d="M2 9C60 3 140 2 298 6"
        fill="none"
        stroke="currentColor"
        strokeWidth="4"
        strokeLinecap="round"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: 1 }}
        transition={{ delay: 0.9, duration: 0.9, ease: "easeInOut" }}
      />
    </svg>
  );
}

/** Warm gradient glows, a faint grid and a refracted "prism" light beam. */
function HeroBackdrop() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0">
      <div className="absolute -right-40 -top-40 h-[36rem] w-[36rem] rounded-full bg-brand-gold/25 blur-3xl" />
      <div className="absolute -left-48 top-1/3 h-[30rem] w-[30rem] rounded-full bg-brand-terracotta/15 blur-3xl" />
      <div
        className="absolute inset-0 opacity-[0.35]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(26,26,26,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(26,26,26,0.06) 1px, transparent 1px)",
          backgroundSize: "56px 56px",
          maskImage: "radial-gradient(ellipse 70% 60% at 50% 30%, black 30%, transparent 75%)",
          WebkitMaskImage:
            "radial-gradient(ellipse 70% 60% at 50% 30%, black 30%, transparent 75%)",
        }}
      />
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Phone mockup                                                        */
/* ------------------------------------------------------------------ */

const PREVIEW_UNIVERSITIES = [
  { rank: 1, name: "MIT", country: "USA", chance: "Reach" },
  { rank: 4, name: "University of Oxford", country: "UK", chance: "Reach" },
  { rank: 32, name: "University of Toronto", country: "Canada", chance: "Target" },
];

/** A stylised, non-interactive preview of the Mini App's home screen. */
function PhonePreview() {
  return (
    <m.div
      initial={{ opacity: 0, y: 40, rotate: 2 }}
      animate={{ opacity: 1, y: 0, rotate: 0 }}
      transition={{ duration: 1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
      className="relative mx-auto w-full max-w-[320px]"
      role="img"
      aria-label="Preview of the UniPrism app showing a 78% match rate and a university shortlist"
    >
      {/* Frame */}
      <div className="relative rounded-[2.75rem] bg-brand-ink p-3 shadow-[0_40px_80px_-30px_rgba(26,26,26,0.55)]">
        <div className="absolute left-1/2 top-5 z-10 h-6 w-24 -translate-x-1/2 rounded-full bg-brand-ink" />
        <div className="overflow-hidden rounded-[2.2rem] bg-brand-cream px-5 pb-6 pt-12">
          <p className="text-xs font-medium text-brand-ink/50">Good evening</p>
          <p className="font-display text-xl font-semibold text-brand-ink">Your shortlist</p>

          {/* Match rate card */}
          <div className="mt-5 flex items-center gap-4 rounded-2xl bg-white p-4 shadow-sm">
            <MatchRing value={78} />
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-brand-ink/50">
                Match rate
              </p>
              <p className="mt-0.5 text-sm font-semibold leading-snug text-brand-ink">
                Strong fit for University of Toronto
              </p>
            </div>
          </div>

          {/* Universities */}
          <ul className="mt-4 space-y-2.5">
            {PREVIEW_UNIVERSITIES.map((uni, i) => (
              <m.li
                key={uni.name}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 1.1 + i * 0.12, duration: 0.5 }}
                className="flex items-center gap-3 rounded-xl bg-white/70 px-3 py-2.5"
              >
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-brand-sand text-xs font-bold text-brand-ink">
                  #{uni.rank}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-semibold text-brand-ink">
                    {uni.name}
                  </span>
                  <span className="block text-xs text-brand-ink/50">{uni.country}</span>
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    uni.chance === "Target"
                      ? "bg-emerald-100 text-emerald-700"
                      : "bg-brand-terracotta/10 text-brand-terracotta"
                  }`}
                >
                  {uni.chance}
                </span>
              </m.li>
            ))}
          </ul>

          {/* Fake tab bar */}
          <div className="mt-5 flex justify-around rounded-2xl bg-white px-2 py-3 text-brand-ink/40">
            <Icon name="globe" size={20} className="text-brand-terracotta" />
            <Icon name="essay" size={20} />
            <Icon name="target" size={20} />
            <Icon name="chat" size={20} />
          </div>
        </div>
      </div>

      {/* Floating cards */}
      <FloatingCard className="-left-4 bottom-10 sm:-left-16" delay={1.4} float={-8}>
        <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-gold/20 text-brand-gold">
          <Icon name="sparkle" size={18} />
        </span>
        <span>
          <span className="block text-xs text-brand-ink/50">Essay audit</span>
          <span className="block text-sm font-semibold text-brand-ink">Score 8.7 / 10</span>
        </span>
      </FloatingCard>

      <FloatingCard className="-right-4 -top-6 sm:-right-14" delay={1.6} float={8}>
        <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-terracotta/15 text-brand-terracotta">
          <Icon name="scholarship" size={18} />
        </span>
        <span>
          <span className="block text-xs text-brand-ink/50">DAAD Scholarship</span>
          <span className="block text-sm font-semibold text-brand-ink">Deadline in 12 days</span>
        </span>
      </FloatingCard>
    </m.div>
  );
}

function MatchRing({ value }: { value: number }) {
  const radius = 24;
  const circumference = 2 * Math.PI * radius;
  return (
    <div className="relative h-16 w-16 shrink-0">
      <svg viewBox="0 0 60 60" className="h-full w-full -rotate-90">
        <circle cx="30" cy="30" r={radius} fill="none" stroke="#F0EBE3" strokeWidth="6" />
        <m.circle
          cx="30"
          cy="30"
          r={radius}
          fill="none"
          stroke="#C65D3B"
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: circumference * (1 - value / 100) }}
          transition={{ delay: 1, duration: 1.4, ease: "easeOut" }}
        />
      </svg>
      <span className="absolute inset-0 grid place-items-center text-sm font-bold text-brand-ink">
        {value}%
      </span>
    </div>
  );
}

interface FloatingCardProps {
  children: ReactNode;
  className: string;
  delay: number;
  /** Vertical drift distance of the idle animation, in px. */
  float: number;
}

function FloatingCard({ children, className, delay, float }: FloatingCardProps) {
  return (
    <m.div
      initial={{ opacity: 0, scale: 0.85 }}
      animate={{ opacity: 1, scale: 1, y: [0, float, 0] }}
      transition={{
        opacity: { delay, duration: 0.5 },
        scale: { delay, duration: 0.5 },
        y: { delay: delay + 0.5, duration: 5, repeat: Infinity, ease: "easeInOut" },
      }}
      className={`absolute z-20 flex items-center gap-3 rounded-2xl border border-white/60 bg-white/90 px-4 py-3 shadow-[0_20px_40px_-20px_rgba(26,26,26,0.35)] backdrop-blur ${className}`}
    >
      {children}
    </m.div>
  );
}
