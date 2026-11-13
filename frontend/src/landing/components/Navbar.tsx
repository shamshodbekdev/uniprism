import { AnimatePresence, m } from "framer-motion";
import { useEffect, useState } from "react";

import { NAV_ITEMS } from "../content";
import { Icon } from "./icons";
import { Logo } from "./Logo";
import { Container, TelegramButton } from "./primitives";

/**
 * Sticky top bar. Transparent over the hero, then gains a frosted
 * background once the page scrolls. Collapses into a sheet on mobile.
 */
export function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-all duration-300 ${
        menuOpen
          ? "border-b border-brand-ink/5 bg-brand-cream"
          : scrolled
            ? "border-b border-brand-ink/5 bg-brand-cream/80 backdrop-blur-xl"
            : "border-b border-transparent"
      }`}
    >
      <Container className="flex h-16 items-center justify-between sm:h-20">
        <a href="#top" aria-label="UniPrism home" className="text-brand-ink">
          <Logo />
        </a>

        <nav aria-label="Primary" className="hidden items-center gap-9 md:flex">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-brand-ink/70 transition-colors hover:text-brand-ink"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="hidden md:block">
          <TelegramButton size="md" />
        </div>

        <button
          type="button"
          onClick={() => setMenuOpen((open) => !open)}
          aria-expanded={menuOpen}
          aria-controls="mobile-menu"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          className="-mr-2 grid h-11 w-11 place-items-center rounded-full text-brand-ink md:hidden"
        >
          <Icon name={menuOpen ? "close" : "menu"} size={24} />
        </button>
      </Container>

      <AnimatePresence>
        {menuOpen && (
          <m.nav
            id="mobile-menu"
            aria-label="Mobile"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden md:hidden"
          >
            <Container className="flex flex-col gap-1 pb-6">
              {NAV_ITEMS.map((item) => (
                <a
                  key={item.href}
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  className="rounded-xl px-3 py-3 text-lg font-medium text-brand-ink hover:bg-brand-sand"
                >
                  {item.label}
                </a>
              ))}
              <TelegramButton size="md" className="mt-3" />
            </Container>
          </m.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
