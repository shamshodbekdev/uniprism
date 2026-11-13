import { AnimatePresence, m } from "framer-motion";
import { useId, useState } from "react";

import { FAQS, type Faq as FaqItem } from "../content";
import { Icon } from "./icons";
import { fadeUp, inView, stagger } from "./motion";
import { Container, SectionHeader } from "./primitives";

export function Faq() {
  // First question starts open so the section never looks empty.
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section id="faq" className="scroll-mt-20 py-24 sm:py-32">
      <Container className="max-w-3xl">
        <SectionHeader eyebrow="FAQ" title="Questions, answered" />

        <m.div {...inView} variants={stagger(0.06)} className="mt-14 space-y-3">
          {FAQS.map((faq, i) => (
            <FaqRow
              key={faq.question}
              faq={faq}
              isOpen={openIndex === i}
              onToggle={() => setOpenIndex(openIndex === i ? null : i)}
            />
          ))}
        </m.div>
      </Container>
    </section>
  );
}

interface FaqRowProps {
  faq: FaqItem;
  isOpen: boolean;
  onToggle: () => void;
}

/** Accessible disclosure: a real <button> with aria-expanded/aria-controls. */
function FaqRow({ faq, isOpen, onToggle }: FaqRowProps) {
  const panelId = useId();

  return (
    <m.div
      variants={fadeUp}
      className={`rounded-2xl border bg-white transition-colors ${
        isOpen ? "border-brand-terracotta/30" : "border-brand-ink/[0.06]"
      }`}
    >
      <h3>
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={isOpen}
          aria-controls={panelId}
          className="flex w-full items-center justify-between gap-6 px-6 py-5 text-left text-base font-semibold text-brand-ink sm:text-lg"
        >
          {faq.question}
          <m.span
            animate={{ rotate: isOpen ? 45 : 0 }}
            transition={{ duration: 0.25 }}
            className={`grid h-8 w-8 shrink-0 place-items-center rounded-full transition-colors ${
              isOpen ? "bg-brand-terracotta text-white" : "bg-brand-sand text-brand-ink"
            }`}
          >
            <Icon name="plus" size={16} strokeWidth={2.25} />
          </m.span>
        </button>
      </h3>

      <AnimatePresence initial={false}>
        {isOpen && (
          <m.div
            id={panelId}
            role="region"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="overflow-hidden"
          >
            <p className="px-6 pb-6 leading-relaxed text-brand-ink/65">{faq.answer}</p>
          </m.div>
        )}
      </AnimatePresence>
    </m.div>
  );
}
