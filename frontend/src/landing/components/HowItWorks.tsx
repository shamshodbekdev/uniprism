import { m } from "framer-motion";

import { STEPS } from "../content";
import { fadeUp, inView, stagger } from "./motion";
import { Container, SectionHeader, TelegramButton } from "./primitives";

export function HowItWorks() {
  return (
    <section id="how-it-works" className="relative scroll-mt-20 bg-brand-sand/60 py-24 sm:py-32">
      <Container>
        <SectionHeader
          eyebrow="How it works"
          title="From first click to acceptance letter"
          description="No downloads, no sign-up forms. If you have Telegram, you're already set up."
        />

        <m.ol
          {...inView}
          variants={stagger(0.15)}
          className="relative mt-16 grid gap-10 md:grid-cols-3 md:gap-8"
        >
          {/* Connector line behind the step numbers (desktop only) */}
          <m.span
            aria-hidden="true"
            variants={{
              hidden: { scaleX: 0 },
              visible: { scaleX: 1, transition: { duration: 1.2, ease: "easeInOut" } },
            }}
            className="absolute left-[16.66%] right-[16.66%] top-8 hidden h-px origin-left bg-gradient-to-r from-brand-terracotta via-brand-gold to-brand-terracotta md:block"
          />

          {STEPS.map((step, i) => (
            <m.li key={step.title} variants={fadeUp} className="relative text-center">
              <span className="relative mx-auto grid h-16 w-16 place-items-center rounded-full border border-brand-terracotta/20 bg-brand-cream font-display text-2xl font-semibold text-brand-terracotta shadow-[0_10px_30px_-12px_rgba(198,93,59,0.5)]">
                {i + 1}
              </span>
              <h3 className="mt-6 font-display text-2xl font-semibold text-brand-ink">
                {step.title}
              </h3>
              <p className="mx-auto mt-3 max-w-xs text-[15px] leading-relaxed text-brand-ink/60">
                {step.description}
              </p>
            </m.li>
          ))}
        </m.ol>

        <m.div {...inView} variants={fadeUp} className="mt-14 flex justify-center">
          <TelegramButton label="Start the bot" />
        </m.div>
      </Container>
    </section>
  );
}
