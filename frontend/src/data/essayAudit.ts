export interface EssayScore {
  overall: number;
  hook: number;
  show_dont_tell: number;
  cliche: number;
  reflection: number;
}

export interface EssayAuditResult {
  id: string;
  overall_score: number;
  hook_score: number;
  show_dont_tell_score: number;
  cliche_score: number;
  reflection_score: number;
  critical_flaws: string[];
  actionable_tips: string[];
  strengths: string[];
  created_at: string;
}

// Mock AI response based on word count + content quality heuristics
export function mockEssayAudit(text: string): EssayAuditResult {
  const wordCount = text.trim().split(/\s+/).length;
  const hasDialogue = /["'].*["']/.test(text);
  const hasNumbers = /\d/.test(text);
  const hasMetaphor = /like|as if|as though/i.test(text);
  const clicheWords = /passion|journey|since i was young|hard work|dream/i;
  const clicheCount = (text.match(clicheWords) || []).length;

  // Heuristic scoring
  const baseScore = Math.min(95, 55 + Math.min(wordCount / 10, 20));
  const hookScore = Math.min(
    100,
    baseScore + (hasDialogue ? 8 : 0) + (hasNumbers ? 5 : 0),
  );
  const showScore = Math.min(
    100,
    baseScore + (hasDialogue ? 10 : 0) + (hasMetaphor ? 5 : 0),
  );
  const clicheScore = Math.max(30, 90 - clicheCount * 15);
  const reflectionScore = Math.min(
    100,
    baseScore + (wordCount > 200 ? 8 : 0),
  );

  const overall = Math.round(
    (hookScore + showScore + clicheScore + reflectionScore) / 4,
  );

  const flaws: string[] = [];
  if (hookScore < 75)
    flaws.push(
      "Opening lacks a strong hook — consider starting with a specific scene or dialogue.",
    );
  if (showScore < 75)
    flaws.push(
      "Too much 'telling' instead of 'showing'. Replace abstract claims with concrete details.",
    );
  if (clicheScore < 70)
    flaws.push(
      "Contains clichés (e.g., 'passion', 'journey'). Rewrite with your unique voice.",
    );
  if (reflectionScore < 75)
    flaws.push(
      "Reflection is surface-level. Dig deeper into what you learned and how you changed.",
    );
  if (wordCount < 150)
    flaws.push(
      `Only ${wordCount} words — Common App essays are typically 250-650 words.`,
    );
  if (flaws.length === 0)
    flaws.push("No critical flaws detected. Strong essay overall!");

  const tips: string[] = [
    "Start with a vivid 1-2 sentence scene instead of a general statement.",
    "Replace abstract adjectives ('amazing', 'incredible') with concrete actions and sensory details.",
    "End with a reflection that connects your past experience to your future goals.",
  ];

  const strengths: string[] = [];
  if (hasDialogue) strengths.push("Uses dialogue to bring the story to life");
  if (hasNumbers) strengths.push("Includes specific numbers and details");
  if (hasMetaphor) strengths.push("Effective use of metaphor and imagery");
  if (wordCount > 200) strengths.push("Good essay length");
  if (strengths.length === 0)
    strengths.push("Clear narrative structure", "Authentic voice");

  return {
    id: crypto.randomUUID(),
    overall_score: overall,
    hook_score: Math.round(hookScore),
    show_dont_tell_score: Math.round(showScore),
    cliche_score: Math.round(clicheScore),
    reflection_score: Math.round(reflectionScore),
    critical_flaws: flaws,
    actionable_tips: tips,
    strengths,
    created_at: new Date().toISOString(),
  };
}

export function scoreColor(score: number): string {
  if (score >= 85) return "text-success";
  if (score >= 70) return "text-gold";
  if (score >= 55) return "text-warning";
  return "text-danger";
}

export function scoreLabel(score: number): string {
  if (score >= 90) return "Outstanding";
  if (score >= 80) return "Excellent";
  if (score >= 70) return "Good";
  if (score >= 55) return "Needs work";
  return "Weak";
}

export function scoreBg(score: number): string {
  if (score >= 85) return "bg-success/15";
  if (score >= 70) return "bg-gold/15";
  if (score >= 55) return "bg-warning/15";
  return "bg-danger/15";
}