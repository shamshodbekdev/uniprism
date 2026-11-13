import { LazyMotion, MotionConfig, domAnimation } from "framer-motion";

import { Faq } from "./components/Faq";
import { Features } from "./components/Features";
import { FinalCta, Footer } from "./components/Footer";
import { Hero } from "./components/Hero";
import { HowItWorks } from "./components/HowItWorks";
import { Navbar } from "./components/Navbar";
import { Stats } from "./components/Stats";

/**
 * The public landing page served at https://uniprism.site/.
 *
 * Sections, top to bottom: hero → features → how it works → stats → FAQ →
 * closing CTA → footer. All copy lives in ./content.ts.
 */
export default function Landing() {
  return (
    // LazyMotion + `m` components load only the DOM animation features this
    // page uses (a fraction of the full framer-motion bundle). `strict` makes
    // an accidental full `motion` import fail loudly in development.
    // MotionConfig respects the OS "reduce motion" setting everywhere.
    <LazyMotion features={domAnimation} strict>
      <MotionConfig reducedMotion="user">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-full focus:bg-brand-ink focus:px-4 focus:py-2 focus:text-white"
        >
          Skip to content
        </a>
        <Navbar />
        <main id="main">
          <Hero />
          <Features />
          <HowItWorks />
          <Stats />
          <Faq />
          <FinalCta />
        </main>
        <Footer />
      </MotionConfig>
    </LazyMotion>
  );
}
