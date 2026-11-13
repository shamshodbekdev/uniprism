import { animate, m, useInView, useReducedMotion } from "framer-motion";
import { useEffect, useRef, useState } from "react";

import { STATS, type Stat } from "../content";
import { fadeUp, inView, stagger } from "./motion";
import { Container, SectionHeader } from "./primitives";

const numberFormat = new Intl.NumberFormat("en-US");

export function Stats() {
  return (
    <section className="relative overflow-hidden bg-brand-ink py-24 sm:py-32">
      {/* Prism light spill */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <div className="absolute -left-32 top-0 h-96 w-96 rounded-full bg-brand-terracotta/25 blur-3xl" />
        <div className="absolute -right-32 bottom-0 h-96 w-96 rounded-full bg-brand-gold/20 blur-3xl" />
      </div>

      <Container className="relative">
        <SectionHeader
          inverted
          eyebrow="By the numbers"
          title="Built on real admissions data"
          description="Every university, essay and question in UniPrism is curated, so you plan with facts instead of rumors."
        />

        <m.dl
          {...inView}
          variants={stagger(0.1)}
          className="mt-16 grid grid-cols-2 gap-px overflow-hidden rounded-3xl border border-white/10 bg-white/10 lg:grid-cols-4"
        >
          {STATS.map((stat) => (
            <StatTile key={stat.label} stat={stat} />
          ))}
        </m.dl>
      </Container>
    </section>
  );
}

function StatTile({ stat }: { stat: Stat }) {
  return (
    <m.div
      variants={fadeUp}
      className="flex flex-col-reverse bg-brand-ink px-4 py-10 text-center sm:px-6"
    >
      <dt className="mt-2 text-sm text-brand-cream/60 sm:text-base">{stat.label}</dt>
      <dd className="font-display text-4xl font-semibold tracking-tight text-brand-cream sm:text-5xl">
        <CountUp to={stat.value} />
        {stat.suffix && <span className="text-brand-gold">{stat.suffix}</span>}
      </dd>
    </m.div>
  );
}

/** Counts from 0 to `to` the first time the number scrolls into view. */
function CountUp({ to }: { to: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const isVisible = useInView(ref, { once: true, margin: "-60px" });
  const prefersReducedMotion = useReducedMotion();
  const [value, setValue] = useState(prefersReducedMotion ? to : 0);

  useEffect(() => {
    if (!isVisible || prefersReducedMotion) return;
    const controls = animate(0, to, {
      duration: 1.6,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (latest) => setValue(Math.round(latest)),
    });
    return () => controls.stop();
  }, [isVisible, prefersReducedMotion, to]);

  return (
    <span ref={ref} className="tabular-nums">
      {numberFormat.format(value)}
    </span>
  );
}
