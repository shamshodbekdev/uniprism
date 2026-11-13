/**
 * Landing page content.
 *
 * All copy, links and numbers live here so that marketing changes never touch
 * the components. Every figure in STATS is a real number from the product
 * (see the `source` notes). Update them as the platform grows.
 */

import type { IconName } from "./components/icons";

export const LINKS = {
  bot: "https://t.me/UniPrismBot",
  channel: "https://t.me/uni_prism",
  support: "https://t.me/uniprism_support",
  github: "https://github.com/shamshodbekdev/uniprism.site",
} as const;

export const NAV_ITEMS = [
  { label: "Features", href: "#features" },
  { label: "How it works", href: "#how-it-works" },
  { label: "FAQ", href: "#faq" },
] as const;

export interface Feature {
  icon: IconName;
  title: string;
  description: string;
  /** Short label shown on the card, e.g. "Free" or "AI". */
  tag?: string;
}

export const FEATURES: Feature[] = [
  {
    icon: "scholarship",
    title: "Scholarships",
    description:
      "A curated list of fully funded programs (DAAD, MEXT, Fulbright and more) with eligibility and deadlines in one place.",
    tag: "Free",
  },
  {
    icon: "essay",
    title: "Essay Audit",
    description:
      "Paste your Common App or personal statement and get structured AI feedback on story, voice, clarity and impact in seconds.",
    tag: "AI",
  },
  {
    icon: "target",
    title: "Match Rate",
    description:
      "Enter your GPA, SAT and IELTS to see your chances at reach, target and safety schools, plus what would raise them.",
    tag: "AI",
  },
  {
    icon: "globe",
    title: "1,002 Universities",
    description:
      "Every QS-ranked university with tuition, acceptance rate, programs and campus facts. Search, filter, compare.",
  },
  {
    icon: "video",
    title: "Study Together",
    description:
      "Open a video study room with up to three friends. Stay accountable and prep for exams side by side.",
  },
  {
    icon: "bolt",
    title: "Flash Quiz",
    description:
      "Rapid-fire SAT Math and Reading & Writing questions. Answer first, win coins and climb the leaderboard.",
  },
  {
    icon: "chat",
    title: "AI Admissions Chat",
    description:
      "Ask anything about applications, tests, visas or financial aid and get a clear, focused answer at any hour.",
  },
  {
    icon: "gift",
    title: "Referral Rewards",
    description:
      "Invite classmates with your personal link and earn coins for every friend who joins, to spend on premium tools.",
  },
];

export interface Step {
  title: string;
  description: string;
}

export const STEPS: Step[] = [
  {
    title: "Start the bot",
    description:
      "Open @UniPrismBot in Telegram and tap Start. No sign-up forms, no passwords: your Telegram account is your login.",
  },
  {
    title: "Use the toolkit",
    description:
      "Shortlist universities, check your match rate, polish your essays and track every scholarship deadline.",
  },
  {
    title: "Get admitted",
    description:
      "Submit stronger applications with confidence, and walk into the university that fits you best.",
  },
];

export interface Stat {
  value: number;
  suffix?: string;
  label: string;
  /** Where the number comes from, kept for maintainers. */
  source: string;
}

export const STATS: Stat[] = [
  { value: 1002, label: "QS-ranked universities", source: "universities table" },
  { value: 89, label: "Countries covered", source: "distinct universities.country" },
  { value: 50, label: "Admitted-student essays", source: "sample_essays table" },
  { value: 200, suffix: "+", label: "Flash quiz questions", source: "quiz_questions table" },
];

export interface Faq {
  question: string;
  answer: string;
}

export const FAQS: Faq[] = [
  {
    question: "Is UniPrism free?",
    answer:
      "Yes. Browsing universities, scholarships, sample essays, deadlines, study rooms and the flash quiz are all free. Two AI tools, Essay Audit and Match Rate, use coins, which you can earn by inviting friends and winning quizzes, or buy in the app.",
  },
  {
    question: "Do I need to install anything?",
    answer:
      "No. UniPrism runs inside Telegram as a Mini App. Open @UniPrismBot, tap Start and the app opens instantly on your phone or desktop.",
  },
  {
    question: "Which universities are included?",
    answer:
      "All 1,002 universities in the QS World University Rankings, across 89 countries, each with tuition, acceptance rate, programs and key facts.",
  },
  {
    question: "How does the AI Essay Audit work?",
    answer:
      "You paste your essay and our AI reviews it the way an admissions reader would: structure, authenticity, specificity and language. You get a score and concrete suggestions you can act on right away.",
  },
  {
    question: "Is my data safe?",
    answer:
      "We only use your public Telegram profile to sign you in. Essays you submit are used only to generate your feedback. You can delete your account at any time from Settings.",
  },
  {
    question: "Who is UniPrism for?",
    answer:
      "High-school and gap-year students applying to universities abroad, especially those navigating the process without a private counselor.",
  },
];
