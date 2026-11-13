import { m } from "framer-motion";

import { FEATURES, type Feature } from "../content";
import { Icon } from "./icons";
import { fadeUp, inView, stagger } from "./motion";
import { Container, SectionHeader } from "./primitives";

/** Accent colors cycle across the cards so the grid doesn't feel uniform. */
const ACCENTS = [
  "bg-brand-terracotta/10 text-brand-terracotta",
  "bg-brand-gold/15 text-[#B67A1C]",
  "bg-brand-ink/5 text-brand-ink",
];

export function Features() {
  return (
    <section id="features" className="scroll-mt-20 py-24 sm:py-32">
      <Container>
        <SectionHeader
          eyebrow="Features"
          title={
            <>
              Everything you need to{" "}
              <span className="italic text-brand-terracotta">apply abroad</span>
            </>
          }
          description="One app replaces a dozen browser tabs, spreadsheets and expensive consultants. Built for students, free to start."
        />

        <m.ul
          {...inView}
          variants={stagger(0.07)}
          className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-4"
        >
          {FEATURES.map((feature, i) => (
            <FeatureCard
              key={feature.title}
              feature={feature}
              accent={ACCENTS[i % ACCENTS.length]}
            />
          ))}
        </m.ul>
      </Container>
    </section>
  );
}

function FeatureCard({ feature, accent }: { feature: Feature; accent: string }) {
  return (
    <m.li
      variants={fadeUp}
      whileHover={{ y: -6 }}
      transition={{ type: "spring", stiffness: 300, damping: 22 }}
      className="group relative flex flex-col rounded-3xl border border-brand-ink/[0.06] bg-white p-7 shadow-[0_1px_2px_rgba(26,26,26,0.04)] transition-shadow duration-300 hover:shadow-[0_24px_48px_-24px_rgba(198,93,59,0.35)]"
    >
      <div className="flex items-start justify-between">
        <span className={`grid h-12 w-12 place-items-center rounded-2xl ${accent}`}>
          <Icon name={feature.icon} size={24} />
        </span>
        {feature.tag && (
          <span className="rounded-full bg-brand-sand px-2.5 py-1 text-xs font-semibold text-brand-ink/70">
            {feature.tag}
          </span>
        )}
      </div>
      <h3 className="mt-6 text-lg font-semibold text-brand-ink">{feature.title}</h3>
      <p className="mt-2 text-[15px] leading-relaxed text-brand-ink/60">{feature.description}</p>

      {/* Gradient edge that fades in on hover */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-8 bottom-0 h-px bg-gradient-to-r from-transparent via-brand-terracotta to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100"
      />
    </m.li>
  );
}
