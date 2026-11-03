// ============================================================
// Profile Strength System (replaces naive admission probability)
// ============================================================

export type ProfileStrength =
  | "outstanding"  // 85-100
  | "strong"       // 70-84
  | "good"         // 55-69
  | "developing"   // 40-54
  | "needs-work";  // 0-39

export type MatchCategory =
  | "likely"       // your profile is strong
  | "match"        // balanced
  | "reach"        // a bit low
  | "high-reach";  // low

export interface MatchInput {
  sat: number;
  ielts?: number;
  toefl?: number;
  gpa: number;
  projectsCount: number;
  activitiesCount: number;
  essayScore?: number; // optional from Essay Audit
}

export interface CategoryResult {
  university: string;
  country: string;
  flag: string;
  category: MatchCategory;
  reasons: string[];
  tips: string[];
}

export interface MatchResult {
  profile_strength: number; // 0-100
  strength_label: ProfileStrength;
  strength_color: "success" | "accent" | "gold" | "warning" | "danger";
  categories: CategoryResult[];
  breakdown: {
    academic: number;      // 0-100
    extracurriculars: number; // 0-100
    essays: number;        // 0-100 (if essayScore provided)
  };
}

// ============================================================
// Mock AI — calculates profile strength (no admission probability)
// ============================================================

const UNIVERSITY_BENCHMARKS = [
  { university: "MIT", country: "USA", flag: "🇺🇸", sat: 1540, gpa: 3.95, ielts: 8.0 },
  { university: "Harvard", country: "USA", flag: "🇺🇸", sat: 1520, gpa: 3.9, ielts: 7.5 },
  { university: "Stanford", country: "USA", flag: "🇺🇸", sat: 1510, gpa: 3.9, ielts: 7.5 },
  { university: "Oxford", country: "UK", flag: "🇬🇧", sat: 1470, gpa: 3.8, ielts: 7.5 },
  { university: "Cambridge", country: "UK", flag: "🇬🇧", sat: 1480, gpa: 3.85, ielts: 7.5 },
  { university: "NUS", country: "Singapore", flag: "🇸🇬", sat: 1420, gpa: 3.7, ielts: 7.0 },
];

function strengthLabel(score: number): ProfileStrength {
  if (score >= 85) return "outstanding";
  if (score >= 70) return "strong";
  if (score >= 55) return "good";
  if (score >= 40) return "developing";
  return "needs-work";
}

function strengthColor(score: number): MatchResult["strength_color"] {
  if (score >= 85) return "success";
  if (score >= 70) return "accent";
  if (score >= 55) return "gold";
  if (score >= 40) return "warning";
  return "danger";
}

function categorize(
  userScore: number,
  benchmarkScore: number,
): MatchCategory {
  const diff = userScore - benchmarkScore;
  if (diff >= 5) return "likely";
  if (diff >= -10) return "match";
  if (diff >= -25) return "reach";
  return "high-reach";
}

function categoryReasons(
  category: MatchCategory,
  userGPA: number,
  benchmarkGPA: number,
  userSAT: number,
  benchmarkSAT: number,
  activitiesCount: number,
): string[] {
  const reasons: string[] = [];

  if (category === "likely") {
    reasons.push("Your academic stats meet or exceed this school's typical profile");
    reasons.push("Strong fit for your current preparation level");
  } else if (category === "match") {
    reasons.push("Your stats are in the typical range for this school");
  } else if (category === "reach") {
    if (userSAT < benchmarkSAT) {
      reasons.push(`SAT is ${benchmarkSAT - userSAT} points below school average`);
    }
    if (userGPA < benchmarkGPA) {
      reasons.push(`GPA is ${(benchmarkGPA - userGPA).toFixed(2)} below typical`);
    }
  } else {
    reasons.push("Academics are significantly below this school's typical range");
    reasons.push("Consider strengthening stats before applying");
  }

  if (activitiesCount < 5) {
    reasons.push("Fewer than 5 activities — add more to strengthen profile");
  }

  return reasons;
}

function categoryTips(category: MatchCategory): string[] {
  if (category === "likely") {
    return [
      "Focus on essays and recommendations",
      "Consider applying Early Action/Decision",
    ];
  }
  if (category === "match") {
    return [
      "Strengthen your essays with specific stories",
      "Add 1-2 leadership roles",
    ];
  }
  if (category === "reach") {
    return [
      "Retake SAT/IELTS to improve scores",
      "Add high-impact extracurriculars",
      "Write a compelling personal narrative",
    ];
  }
  return [
    "Consider a gap year to strengthen profile",
    "Focus on match schools first",
    "Get a top mentor for guidance",
  ];
}

export function mockMatchProfile(input: MatchInput): MatchResult {
  // Academic score
  const satScore = Math.min(100, ((input.sat - 400) / 1200) * 100);
  const ieltsScore = input.ielts ? (input.ielts / 9) * 100 : 0;
  const toeflScore = input.toefl ? (input.toefl / 120) * 100 : 0;
  const langScore = Math.max(ieltsScore, toeflScore);
  const gpaScore = (input.gpa / 4.0) * 100;

  const academic = Math.round(satScore * 0.4 + gpaScore * 0.4 + langScore * 0.2);

  // Extracurriculars score
  const extracurriculars = Math.min(
    100,
    input.projectsCount * 15 + input.activitiesCount * 8,
  );

  // Essays score
  const essays = input.essayScore ?? Math.round((academic + extracurriculars) / 2);

  // Profile strength (weighted)
  const profile_strength = Math.round(
    academic * 0.5 + extracurriculars * 0.3 + essays * 0.2,
  );

  // Categories per university
  const categories: CategoryResult[] = UNIVERSITY_BENCHMARKS.map((uni) => {
    const userScore = input.sat * 0.5 + input.gpa * 250 + (langScore / 100) * 1000;
    const benchScore = uni.sat * 0.5 + uni.gpa * 250 + (uni.ielts / 9) * 100 * 10;

    const category = categorize(userScore, benchScore);
    return {
      university: uni.university,
      country: uni.country,
      flag: uni.flag,
      category,
      reasons: categoryReasons(
        category,
        input.gpa,
        uni.gpa,
        input.sat,
        uni.sat,
        input.activitiesCount + input.projectsCount,
      ),
      tips: categoryTips(category),
    };
  });

  return {
    profile_strength,
    strength_label: strengthLabel(profile_strength),
    strength_color: strengthColor(profile_strength),
    categories,
    breakdown: {
      academic,
      extracurriculars,
      essays,
    },
  };
}

// ============================================================
// Labels
// ============================================================

export const STRENGTH_LABELS: Record<ProfileStrength, string> = {
  outstanding: "Outstanding",
  strong: "Strong",
  good: "Good",
  developing: "Developing",
  "needs-work": "Needs Work",
};

export const CATEGORY_LABELS: Record<
  MatchCategory,
  { label: string; color: string; icon: string }
> = {
  likely: { label: "Likely", color: "success", icon: "success" },
  match: { label: "Match", color: "accent", icon: "match" },
  reach: { label: "Reach", color: "gold", icon: "target" },
  "high-reach": { label: "High Reach", color: "danger", icon: "warning" },
};