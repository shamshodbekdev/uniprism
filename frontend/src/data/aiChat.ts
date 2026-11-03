export interface AIMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: number;
}

// Predefined responses for demo (mock)
const CANNED_RESPONSES: Record<string, string> = {
  "what is the best time to start preparing?":
    "Start at least 12-18 months before your target deadline. Focus on: 1) SAT/IELTS prep (3-6 months), 2) Extracurricular activities (ongoing), 3) Essays (2-3 months before deadline). Consistency beats intensity.",

  "how many universities should i apply to?":
    "Aim for 8-12 universities: 2-3 reach schools (top choices), 4-5 match schools (realistic), 2-3 safety schools (likely admission). Balance is key — don't overextend on applications.",

  "what makes a strong common app essay?":
    "Strong essays: 1) Show vulnerability + growth, 2) Use specific details (not clichés), 3) Reveal your values + curiosity, 4) Have a clear arc (before → change → after). Read it aloud — if it sounds generic, rewrite.",

  "how important is sat for ivy league?":
    "SAT is one factor among many. Ivy League schools are test-optional now but strong scores (1500+) help. More important: GPA, extracurriculars, essays, and demonstrated impact. Don't sacrifice other areas for SAT.",

  "should i apply early action or regular decision?":
    "Early Action (EA) benefits: 1) Higher acceptance rate (sometimes), 2) Less competition, 3) Earlier peace of mind. But only if your application is ready by November. Regular Decision gives you more time to strengthen your profile.",

  "what extracurriculars do top universities look for?":
    "Depth > breadth. Top schools prefer: 1) 2-4 activities with real impact, 2) Leadership roles, 3) Long-term commitment (2+ years), 4) Unique/authentic interests. Avoid 'checklist' activities — be genuine.",

  "how do i get financial aid as an international student?":
    "Options: 1) Need-based aid (Harvard, MIT, Yale — best for internationals), 2) Merit scholarships (DAAD, MEXT, Fulbright), 3) Country-specific grants. Apply to need-blind schools if you need full aid. Check each school's international aid policy.",

  "what should i do if i get rejected?":
    "1) Don't panic — rejection is not failure, 2) Consider gap year to strengthen profile, 3) Apply to more schools next cycle, 4) Transfer after 1-2 years (many successful paths). Learn from feedback if available.",

  "what is demonstrated interest?":
    "Demonstrated interest = showing genuine enthusiasm for a school. Ways to show: 1) Attend info sessions, 2) Email admissions with specific questions, 3) Visit campus (or virtual tour), 4) Mention why the school in your essay. Not all schools track it, but it can help at match schools.",

  "how do i choose my major?":
    "1) Reflect on what you naturally spend time on, 2) Take intro courses (Coursera, edX), 3) Talk to people in fields you're curious about, 4) Remember: many students change majors. Choose a direction, not a life sentence.",
};

const GREETING =
  "Hi! 👋 I'm your UniPrism AI assistant. I can help you with:\n\n• College admissions strategy\n• Essay writing tips\n• SAT/IELTS prep\n• Scholarship applications\n• Extracurricular planning\n\nWhat would you like to know?";

const OFF_TOPIC_RESPONSE =
  "I'm specialized in **college admissions** and **study abroad** topics only. I can't help with that question, but try asking me about:\n\n• Essay tips\n• SAT/IELTS prep\n• Scholarship applications\n• University selection\n• Application strategy";

const SUGGESTED_QUESTIONS = [
  "What is the best time to start preparing?",
  "How many universities should I apply to?",
  "What makes a strong Common App essay?",
  "How do I get financial aid as an international student?",
  "What extracurriculars do top universities look for?",
];

// Guardrail keywords — only answer admission-related questions
const ADMISSION_KEYWORDS = [
  "college", "university", "admission", "apply", "application", "essay",
  "sat", "ielts", "toefl", "gpa", "scholarship", "grant", "financial aid",
  "extracurricular", "activity", "ivy", "league", "early action", "early decision",
  "regular decision", "common app", "recommendation", "interview", "major",
  "study abroad", "student visa", "f-1", "university", "school", "campus",
  "deadline", "portfolio", "resume", "cv", "match", "reach", "safety",
  "undergraduate", "graduate", "master", "bachelor", "phd",
];

const OFF_TOPIC_KEYWORDS = [
  "weather", "football", "soccer", "movie", "music", "recipe", "cook",
  "president", "politics", "crypto", "bitcoin", "stock", "dating",
  "game", "play", "song", "joke", "story",
];

export function isAdmissionRelated(message: string): boolean {
  const lower = message.toLowerCase();

  // Check off-topic first (higher priority)
  if (OFF_TOPIC_KEYWORDS.some((kw) => lower.includes(kw))) {
    return false;
  }

  // Check admission keywords
  if (ADMISSION_KEYWORDS.some((kw) => lower.includes(kw))) {
    return true;
  }

  // If matches a canned response — it's admission-related
  if (CANNED_RESPONSES[lower.trim()]) {
    return true;
  }

  // Default: allow (soft guardrail for demo)
  return true;
}

export function getAIResponse(message: string): string {
  const lower = message.toLowerCase().trim();

  // Greeting
  if (
    ["hi", "hello", "hey", "salom", "assalom"].some((g) =>
      lower.startsWith(g),
    )
  ) {
    return GREETING;
  }

  // Guardrail check
  if (!isAdmissionRelated(message)) {
    return OFF_TOPIC_RESPONSE;
  }

  // Canned response
  const canned = CANNED_RESPONSES[lower];
  if (canned) return canned;

  // Fallback: help redirect
  return `That's a great question! In the full version, our Gemini-powered AI will give you a personalized answer.\n\nFor now, try asking one of these:\n\n${SUGGESTED_QUESTIONS.slice(0, 3).map((q) => `• ${q}`).join("\n")}`;
}

export { GREETING, SUGGESTED_QUESTIONS, OFF_TOPIC_RESPONSE };