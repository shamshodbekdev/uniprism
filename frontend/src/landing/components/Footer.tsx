import { m } from "framer-motion";

import { LINKS, NAV_ITEMS } from "../content";
import { Icon, type IconName } from "./icons";
import { Logo } from "./Logo";
import { fadeUp, inView } from "./motion";
import { Container, TelegramButton } from "./primitives";

/** Closing call-to-action banner shown above the footer. */
export function FinalCta() {
  return (
    <section className="pb-24 sm:pb-32">
      <Container>
        <m.div
          {...inView}
          variants={fadeUp}
          className="relative overflow-hidden rounded-[2.5rem] bg-brand-terracotta px-6 py-16 text-center sm:px-16 sm:py-20"
        >
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            <div className="absolute -right-20 -top-24 h-80 w-80 rounded-full bg-brand-gold/40 blur-3xl" />
            <div className="absolute -bottom-32 -left-16 h-80 w-80 rounded-full bg-brand-ink/25 blur-3xl" />
            {/* Prism outline echoing the logo */}
            <svg
              viewBox="0 0 32 32"
              className="absolute -bottom-10 -right-6 h-64 w-64 rotate-12 text-white/15"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.2"
              strokeLinejoin="round"
            >
              <path d="M16 6.5l9.5 17h-19z" />
              <path d="M20.8 15L32 11M20.8 15L32 17.4" strokeLinecap="round" />
            </svg>
          </div>

          <div className="relative">
            <h2 className="mx-auto max-w-2xl text-balance font-display text-4xl font-semibold leading-tight tracking-tight text-white sm:text-5xl">
              Your dream university is one tap away
            </h2>
            <p className="mx-auto mt-5 max-w-lg text-lg text-white/80">
              Join UniPrism in Telegram and start building a stronger application today.
            </p>
            <div className="mt-10 flex justify-center">
              <TelegramButton className="!bg-brand-ink hover:!bg-black" />
            </div>
          </div>
        </m.div>
      </Container>
    </section>
  );
}

const SOCIAL_LINKS: { label: string; href: string; icon: IconName }[] = [
  { label: "Telegram bot", href: LINKS.bot, icon: "telegram" },
  { label: "GitHub", href: LINKS.github, icon: "github" },
  { label: "Contact support", href: LINKS.support, icon: "mail" },
];

export function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-brand-ink/[0.06]">
      <Container className="grid gap-12 py-14 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Logo className="text-brand-ink" />
          <p className="mt-4 max-w-xs text-sm leading-relaxed text-brand-ink/60">
            The admissions companion for students applying to top universities worldwide.
          </p>
          <div className="mt-6 flex gap-3">
            {SOCIAL_LINKS.map((link) => (
              <a
                key={link.label}
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={link.label}
                className="grid h-10 w-10 place-items-center rounded-full bg-brand-sand text-brand-ink/70 transition-colors hover:bg-brand-terracotta hover:text-white"
              >
                <Icon name={link.icon} size={18} />
              </a>
            ))}
          </div>
        </div>

        <FooterColumn
          title="Product"
          links={[
            ...NAV_ITEMS.map((item) => ({ label: item.label, href: item.href })),
            { label: "Open the app", href: LINKS.bot, external: true },
          ]}
        />
        <FooterColumn
          title="Connect"
          links={[
            { label: "Telegram channel", href: LINKS.channel, external: true },
            { label: "Contact support", href: LINKS.support, external: true },
            { label: "Source code", href: LINKS.github, external: true },
          ]}
        />
      </Container>

      <Container className="flex flex-col items-center justify-between gap-3 border-t border-brand-ink/[0.06] py-6 text-sm text-brand-ink/50 sm:flex-row">
        <p>© {year} UniPrism. All rights reserved.</p>
        <p>Built for students applying abroad.</p>
      </Container>
    </footer>
  );
}

interface FooterLink {
  label: string;
  href: string;
  external?: boolean;
}

function FooterColumn({ title, links }: { title: string; links: FooterLink[] }) {
  return (
    <div>
      <h3 className="text-sm font-semibold text-brand-ink">{title}</h3>
      <ul className="mt-4 space-y-3">
        {links.map((link) => (
          <li key={link.label}>
            <a
              href={link.href}
              {...(link.external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
              className="text-sm text-brand-ink/60 transition-colors hover:text-brand-terracotta"
            >
              {link.label}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
