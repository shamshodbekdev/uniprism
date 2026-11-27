import type { IconName } from "@/components/icons";

/**
 * UniSpeak catalog. Scenario keys must match SCENARIOS in
 * backend/app/integrations/gemini/prompts/unispeak.py.
 */

export type SectionId = "ielts" | "cefr" | "daily" | "visa" | "admissions";
export type Gender = "female" | "male";
export type Emotion = "neutral" | "happy" | "passionate" | "angry" | "frustrated";

export interface Variant {
  key: string;
  title: string;
  subtitle: string;
  minutes: number;
  /** Daily Talk: the avatar mood; Visa: a flag. */
  emotion?: Emotion;
  flag?: string;
  /** Shown before and during the session (e.g. harsh-language roleplay). */
  warning?: string;
  /** VIP plan only (backend Scenario.vip_only); the server closes with 4402 otherwise. */
  vip?: boolean;
}

/** The VIP Personal Mentor scenario (Daily Talk section). */
export const MENTOR_SCENARIO = "daily_mentor";

export const ROLEPLAY_WARNING = "This is a roleplay. The AI may use harsh language. Do not take it personally.";

export interface Section {
  id: SectionId;
  title: string;
  tagline: string;
  description: string;
  icon: IconName;
  /** Tailwind classes for the section's colour (hero gradients, chips). */
  gradient: string;
  tint: string;
  scoreLabel: string;
  variantLabel: string;
  needsSchool?: boolean;
  variants: Variant[];
  tips: string[];
}

export const SECTIONS: Section[] = [
  {
    id: "ielts",
    title: "IELTS Speaking",
    tagline: "Band score 0–9",
    description:
      "A real examiner runs Parts 1, 2 and 3. In Part 2 your cue card stays on screen through the 1-minute preparation and the 2-minute talk. Then you get a band score on all four official criteria.",
    icon: "award",
    gradient: "from-rose-500 to-red-600",
    tint: "bg-rose-500/10 text-rose-600 dark:text-rose-400",
    scoreLabel: "Band",
    variantLabel: "Choose a test",
    variants: [
      { key: "ielts_full", title: "Full test", subtitle: "Parts 1, 2 and 3, like exam day", minutes: 14 },
      { key: "ielts_part1", title: "Part 1", subtitle: "Introduction and familiar topics", minutes: 5 },
      { key: "ielts_part2", title: "Part 2", subtitle: "Cue card · 1 min to prepare, 2 min to speak", minutes: 5 },
      { key: "ielts_part3", title: "Part 3", subtitle: "Abstract discussion questions", minutes: 6 },
    ],
    tips: [
      "Answer in full sentences and give reasons and examples.",
      "In Part 2, use the minute to plan, then talk for the full 2 minutes.",
      "It's fine to ask the examiner to repeat a question.",
    ],
  },
  {
    id: "cefr",
    title: "CEFR Speaking",
    tagline: "Level A1–C1 · 75 points",
    description:
      "The exact multilevel format with real exam questions: 3 short questions, two pictures to compare, a 2-minute talk and a for/against argument, each with its own timer. Each part is scored like the real exam and you get your CEFR level on the 75-point scale.",
    icon: "target",
    gradient: "from-sky-500 to-indigo-600",
    tint: "bg-sky-500/10 text-sky-600 dark:text-sky-400",
    scoreLabel: "Level",
    variantLabel: "Test",
    variants: [
      { key: "cefr_full", title: "Speaking test", subtitle: "Parts 1.1, 1.2, 2 and 3 · about 12 minutes", minutes: 12 },
    ],
    tips: [
      "Part 1.1: 30 seconds per answer. Part 1.2: 45 seconds for the picture, then 2 questions.",
      "Parts 2 and 3: 1 minute to prepare (your mic is off), then 2 minutes to speak.",
      "Part 3 rewards arguments for AND against before your conclusion.",
    ],
  },
  {
    id: "daily",
    title: "Daily Talk",
    tagline: "Lesson with a teacher",
    description:
      "A real English lesson with an AI teacher who has real moods. They find your level, explain in Uzbek when you need it and teach you something new every turn.",
    icon: "chat",
    gradient: "from-amber-400 to-orange-500",
    tint: "bg-amber-500/10 text-amber-600 dark:text-amber-400",
    scoreLabel: "Score",
    variantLabel: "Pick a mood",
    variants: [
      { key: "daily_happy", title: "Happy", subtitle: "Cheerful, celebrates progress", minutes: 10, emotion: "happy" },
      { key: "daily_passionate", title: "Passionate", subtitle: "Energetic, makes you argue", minutes: 10, emotion: "passionate" },
      {
        key: "daily_angry",
        title: "Angry",
        subtitle: "Strict, harsh teacher",
        minutes: 10,
        emotion: "angry",
        warning: ROLEPLAY_WARNING,
      },
      { key: "daily_frustrated", title: "Frustrated", subtitle: "Tired, asks your advice", minutes: 10, emotion: "frustrated" },
      {
        key: MENTOR_SCENARIO,
        title: "Personal Mentor",
        subtitle: "VIP · knows your results, coaches your weak spots",
        minutes: 10,
        emotion: "happy",
        vip: true,
      },
    ],
    tips: [
      "Ask questions back. Real conversations go both ways.",
      "Try every new word or phrase the teacher gives you, out loud.",
      "Don't worry about mistakes, just keep talking.",
    ],
  },
  {
    id: "visa",
    title: "Visa Interview",
    tagline: "Approval chance %",
    description:
      "Face a consular officer for your study visa: one question at a time, 2–5 minutes, like a real window. Then you get an estimated approval chance with the reasons behind it.",
    icon: "plane",
    gradient: "from-emerald-500 to-teal-600",
    tint: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
    scoreLabel: "Chance",
    variantLabel: "Choose a country",
    variants: [
      { key: "visa_us", title: "United States", subtitle: "F-1 student visa", minutes: 5, flag: "🇺🇸" },
      { key: "visa_uk", title: "United Kingdom", subtitle: "Student visa credibility interview", minutes: 5, flag: "🇬🇧" },
      { key: "visa_canada", title: "Canada", subtitle: "Study permit", minutes: 5, flag: "🇨🇦" },
      { key: "visa_australia", title: "Australia", subtitle: "Genuine Student requirement", minutes: 5, flag: "🇦🇺" },
      { key: "visa_schengen", title: "Schengen", subtitle: "National (D) study visa", minutes: 5, flag: "🇪🇺" },
    ],
    tips: [
      "Answer directly and briefly. Officers dislike memorised speeches.",
      "Know your exact program, tuition and who pays for it.",
      "Show clear plans and ties to your home country.",
    ],
  },
  {
    id: "admissions",
    title: "University Interview",
    tagline: "Admissions prep · 0–100",
    description:
      "A live admissions interview for your target university and major, scored on content, structure, authenticity, impact and spoken English.",
    icon: "scholarship",
    gradient: "from-violet-500 to-fuchsia-600",
    tint: "bg-violet-500/10 text-violet-600 dark:text-violet-400",
    scoreLabel: "Score",
    variantLabel: "Interviewer style",
    needsSchool: true,
    variants: [
      { key: "admissions_friendly", title: "Friendly officer", subtitle: "Warm and encouraging, great first run", minutes: 10 },
      { key: "admissions_tough", title: "Tough Oxbridge tutor", subtitle: "Probes your reasoning and pushes back", minutes: 10 },
    ],
    tips: [
      "Use real stories: situation, what you did, and the result.",
      "Know why THIS university, with specific programs or professors.",
      "Pause to think. It sounds more natural than rushing.",
    ],
  },
];

export function sectionById(id: string | undefined): Section | undefined {
  return SECTIONS.find((s) => s.id === id);
}

export function sectionForScenario(key: string): Section | undefined {
  return SECTIONS.find((s) => s.variants.some((v) => v.key === key));
}

export function variantByKey(key: string): Variant | undefined {
  for (const s of SECTIONS) {
    const v = s.variants.find((x) => x.key === key);
    if (v) return v;
  }
  return undefined;
}

// ---------- API shapes (backend app/services/unispeak_scoring.py) ----------

export interface Quota {
  limit: number;
  used: number;
  remaining: number;
  resets_at: string;
  /** Premium or VIP: no daily limit (limit/remaining are then placeholders). */
  unlimited?: boolean;
  /** Plan in force. */
  plan?: "free" | "premium" | "vip";
}

export interface TranscriptTurn {
  role: "user" | "model";
  text: string;
}

export interface Criterion {
  key: string;
  name: string;
  score: number;
  max: number;
  feedback: string;
}

export interface Correction {
  original: string;
  better: string;
  note: string;
}

export interface Evaluation {
  mode: SectionId;
  headline: { value: number; max: number; label: string; caption?: string };
  summary: string;
  /** The same summary in Uzbek (older reports may lack it). */
  summary_uz?: string;
  /** Daily Talk: what the teacher taught in this lesson. */
  learned?: string[];
  criteria: Criterion[];
  strengths: string[];
  improvements: string[];
  corrections: Correction[];
  estimated_cefr: string | null;
  verdict: string | null;
  reasons_for: string[];
  reasons_against: string[];
  audio_used: boolean;
}

export interface SessionSummary {
  id: number;
  mode: SectionId;
  scenario: string;
  title: string;
  persona_name: string;
  voice: Gender | null;
  university: string | null;
  major: string | null;
  started_at: string;
  duration_seconds: number | null;
  end_reason: string | null;
  turn_count: number;
  score: number | null;
  score_label: string | null;
  evaluated: boolean;
  /** False when the session didn't use up a daily session (e.g. the AI couldn't hear you). */
  counted: boolean;
}

export interface SessionDetail extends SessionSummary {
  transcript: TranscriptTurn[];
  evaluation: Evaluation | null;
  user_words: number;
  /** Enough of the user's speech to produce a score. */
  scorable: boolean;
}

// ---------- live session stages (backend live_interview_service.py) ----------

export interface StageCard {
  kind: "cue_card" | "topic" | "picture" | "statement";
  title: string;
  intro?: string;
  bullets?: string[];
  pros?: string[];
  cons?: string[];
  /** Paths under /unispeak/ in the app's public folder (CEFR Part 1.2 shows two). */
  images?: string[];
}

export type StagePhase = "listen" | "answer" | "prep" | "talk" | "closing";

export interface StageInfo {
  index: number;
  total: number;
  kind: "talk" | "say" | "ask" | "prep" | "close";
  part: string;
  label: string;
  phase: StagePhase;
  seconds: number | null;
  card: StageCard | null;
}

export function stageImageUrl(path: string): string {
  return `${import.meta.env.BASE_URL}unispeak/${path}`;
}

// ---------- display helpers ----------

/** 0..1 quality of a criterion or headline, used for colours. */
export function ratio(value: number, max: number): number {
  return max > 0 ? Math.max(0, Math.min(1, value / max)) : 0;
}

export function toneFor(r: number): { text: string; bar: string; soft: string } {
  if (r >= 0.78) return { text: "text-success", bar: "bg-success", soft: "bg-success/10" };
  if (r >= 0.6) return { text: "text-gold", bar: "bg-gold", soft: "bg-gold/10" };
  if (r >= 0.45) return { text: "text-warning", bar: "bg-warning", soft: "bg-warning/10" };
  return { text: "text-danger", bar: "bg-danger", soft: "bg-danger/10" };
}

export const CEFR_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
/** Points on the CEFR scale (backend CEFR_MAX_POINTS). */
export const CEFR_MAX_POINTS = 75;
/** Lowest points for each level on the 75-point scale (backend CEFR_POINT_BANDS). */
export const CEFR_THRESHOLDS: Record<string, number> = {
  A1: 0,
  A2: 20,
  B1: 38,
  B2: 51,
  C1: 65,
};
/** Levels of the national multilevel exam (C1 is the highest). */
export const CEFR_EXAM_LEVELS = ["A1", "A2", "B1", "B2", "C1"] as const;

export function formatDuration(seconds: number | null | undefined): string {
  if (!seconds || seconds < 1) return "0s";
  if (seconds < 60) return `${seconds}s`;
  return `${Math.round(seconds / 60)} min`;
}

export function formatClock(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function formatSessionDate(iso: string): string {
  const d = new Date(iso);
  const today = new Date();
  const yesterday = new Date();
  yesterday.setDate(today.getDate() - 1);
  const time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === today.toDateString()) return `Today, ${time}`;
  if (d.toDateString() === yesterday.toDateString()) return `Yesterday, ${time}`;
  return d.toLocaleDateString([], { day: "numeric", month: "short" }) + `, ${time}`;
}
