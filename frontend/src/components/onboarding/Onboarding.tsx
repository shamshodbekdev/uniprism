import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import { OnboardingSlide } from "./OnboardingSlide";
import { useOnboardingStore } from "@/store/onboardingStore";

interface Slide {
  icon: IconName;
  title: string;
  description: string;
  gradient: string;
}

const SLIDES: Slide[] = [
  {
    icon: "sparkles",
    title: "Welcome to UniPrism",
    description:
      "Your AI-powered companion for getting into the world's top universities.",
    gradient: "bg-accent-soft text-accent",
  },
  {
    icon: "essay",
    title: "AI Essay Audit",
    description:
      "Get instant feedback on your Common App essays from our trained AI.",
    gradient: "bg-success-soft text-success",
  },
  {
    icon: "match",
    title: "Match Rate Calculator",
    description:
      "Discover which universities match your profile — and what to improve.",
    gradient: "bg-gold-soft text-gold",
  },
  {
    icon: "portfolio",
    title: "Real Student Portfolios",
    description:
      "Learn from 1000+ admitted students from MIT, Harvard, Oxford, and more.",
    gradient: "bg-accent-soft text-accent",
  },
  {
    icon: "chat",
    title: "Live Chat & AI Assistant",
    description:
      "Talk to other students or ask our AI any admissions-related question.",
    gradient: "bg-success-soft text-success",
  },
];

export function Onboarding() {
  const [index, setIndex] = useState(0);
  const { complete } = useOnboardingStore();

  const isLast = index === SLIDES.length - 1;
  const slide = SLIDES[index];

  const next = () => {
    if (isLast) {
      complete();
    } else {
      setIndex((i) => i + 1);
    }
  };

  const skip = () => complete();

  return (
    <div className="flex min-h-screen flex-col bg-surface-primary">
      {/* Top bar */}
      <div className="safe-top flex items-center justify-between px-6 pt-4">
        <div className="flex gap-2">
          {SLIDES.map((_, i) => (
            <span
              key={i}
              className={`h-1.5 rounded-full transition-all duration-300 ${
                i === index ? "w-6 bg-accent" : "w-1.5 bg-border"
              }`}
            />
          ))}
        </div>
        {!isLast && (
          <button
            type="button"
            onClick={skip}
            className="text-xs text-content-muted transition-colors hover:text-content-primary"
          >
            Skip
          </button>
        )}
      </div>

      {/* Slides */}
      <div className="flex-1">
        <AnimatePresence mode="wait">
          <motion.div
            key={index}
            initial={{ opacity: 0, x: 40 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -40 }}
            transition={{ duration: 0.25 }}
            className="h-full"
          >
            <OnboardingSlide
              icon={slide.icon}
              title={slide.title}
              description={slide.description}
              gradient={slide.gradient}
            />
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Action */}
      <div className="safe-bottom space-y-3 px-6 pb-6">
        <Button
          fullWidth
          onClick={next}
          rightIcon={isLast ? undefined : <Icon name="arrow-right" size={16} />}
          leftIcon={isLast ? <Icon name="sparkles" size={16} /> : undefined}
        >
          {isLast ? "Get Started" : "Next"}
        </Button>
        {!isLast && (
          <button
            type="button"
            onClick={skip}
            className="w-full text-center text-xs text-content-faint transition-colors hover:text-content-primary"
          >
            Skip onboarding
          </button>
        )}
      </div>
    </div>
  );
}