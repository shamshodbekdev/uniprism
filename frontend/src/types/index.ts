/**
 * Shared TypeScript types across the app.
 */

// ---------- User ----------
export interface User {
  telegram_id: number;
  username: string | null;
  full_name: string | null;
  phone_number: string | null;
  /** Telegram profile picture; null → default avatar. */
  photo_url: string | null;
  coin_balance: number;
  streak_count: number;
  rating_average: number;
  rating_count: number;
  referred_by: number | null;
  /** Settings → notification preferences (stored server-side). */
  notify_push: boolean;
  notify_deadlines: boolean;
  notify_email: boolean;
  /** UniSpeak Premium: unlimited UniSpeak sessions while active. */
  subscription_plan?: "free" | "premium" | "vip";
  subscription_expires_at?: string | null;
  /** Plan in force ("free" once a paid plan expires). */
  plan?: "free" | "premium" | "vip";
  /** Premium benefits: unlimited UniSpeak, priority AI (VIP includes them). */
  is_premium?: boolean;
  /** VIP-only features: Personal Mentor, exclusive materials, 1-on-1 support. */
  is_vip?: boolean;
  created_at: string;
}

export type NotificationPrefKey = "notify_push" | "notify_deadlines" | "notify_email";

export interface UserSettingsUpdate {
  full_name?: string;
  notify_push?: boolean;
  notify_deadlines?: boolean;
  notify_email?: boolean;
}

// ---------- Auth ----------
export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: User;
}

// ---------- Wallet ----------
export interface CoinPackage {
  id: "pack_10" | "pack_50" | "pack_100";
  coins: number;
  price_som: number;
  label: string;
  badge?: "bestseller" | "max";
  highlight: boolean;
}

export interface Transaction {
  id: number;
  telegram_id: number;
  amount: number;
  reason: TransactionReason;
  created_at: string;
}

export type TransactionReason =
  | "PURCHASE_10"
  | "PURCHASE_50"
  | "PURCHASE_100"
  | "REFERRAL"
  | "ESSAY_AUDIT"
  | "MATCH_RATE"
  | "GRANT_LIST"
  | "FLASH_QUIZ"
  | "FACULTY_CONNECT"
  | "INTERVIEW_EVAL"
  | "EXTRACURRICULAR"
  | "ADMIN_GRANT"
  | "ADMIN_DEDUCT"
  | "PROMO_CODE";

// ---------- Essay ----------
export interface EssayAuditRequest {
  essay_text: string;
  prompt_type?: "common_app" | "supplemental" | "scholarship";
}

export interface EssayAuditResponse {
  id: string;
  overall_score: number;
  hook_score: number;
  show_dont_tell_score: number;
  cliche_score: number;
  reflection_score: number;
  critical_flaws: string[];
  actionable_tips: string[];
  strengths: string[];
  coins_spent: number;
  remaining_balance: number;
  created_at: string;
}

export interface EssayHistoryItem {
  id: string;
  overall_score: number;
  created_at: string;
}

export interface EssayHistoryResponse {
  items: EssayHistoryItem[];
  total: number;
}

// ---------- Match Rate ----------
export interface MatchRateRequest {
  sat_total: number;
  sat_math?: number;
  sat_ebrw?: number;
  ielts?: number;
  toefl?: number;
  gpa: number;
  extracurriculars?: string[];
  family_income_usd?: number;
}

export interface MatchRateResponse {
  university: string;
  match_rate: number;
  gap_analysis: string[];
  recommendation: string;
}

// ---------- API ----------
export interface ApiError {
  detail: string;
  code?: string;
}

// ---------- Common ----------
export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

// ---------- Faculty Connect ----------
export interface FacultySearchRequest {
  topic: string;
  student_skills: string;
  student_name: string;
  max_results?: number;
}

export interface ProfessorProfile {
  openalex_id: string;
  name: string;
  institution: string;
  country: string | null;
  works_count: number;
  cited_by_count: number;
  orcid: string | null;
  homepage_url: string | null;
  top_topics: string[];
}

export interface PaperSummary {
  title: string;
  year: number | null;
  key_finding: string;
  current_challenge: string;
  student_role: string;
}

export interface ColdEmail {
  subject: string;
  body: string;
  word_count: number;
}

export interface FacultyMatch {
  professor: ProfessorProfile;
  paper: PaperSummary;
  email: ColdEmail;
  match_score: number;
}

export interface FacultySearchResponse {
  topic: string;
  matches: FacultyMatch[];
  coins_spent: number;
  remaining_balance: number;
}

export interface MatchAssessmentRequest {
  target_university: string;
  sat_total?: number | null;
  sat_math?: number | null;
  sat_ebrw?: number | null;
  ielts?: number | null;
  toefl?: number | null;
  gpa: number;
  extracurriculars?: string[];
  intended_major?: string | null;
  country?: string;
}

export interface MatchDimensions {
  academic: number;
  tests: number;
  extracurriculars: number;
  awards: number;
  research: number;
  fit: number;
}

export interface MatchAssessmentResponse {
  id: string;
  target_university: string;
  overall_score: number;
  category: "Likely" | "Match" | "Reach" | "High Reach";
  dimensions: MatchDimensions;
  strengths: string[];
  gaps: string[];
  actionable_tips: string[];
  disclaimer: string;
  coins_spent: number;
  remaining_balance: number;
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatRequest {
  message: string;
  history?: ChatMessage[];
}

export interface ChatResponse {
  reply: string;
  refused: boolean;
  created_at: string;
}

export interface ScholarshipMatchRequest {
  country?: string;
  level?: "bachelor" | "master" | "phd" | "any";
  gpa: number;
  ielts?: number | null;
  sat_total?: number | null;
  field?: string;
}

export interface ScholarshipMatch {
  id: string;
  name: string;
  country: string;
  level: string;
  amount_usd: number | string;
  deadline: string;
  link: string;
  description: string;
  eligible: boolean;
  match_score: number;
  reason: string;
}

export interface ScholarshipMatchResponse {
  matches: ScholarshipMatch[];
  total_candidates: number;
  coins_spent: number;
  remaining_balance: number;
}

export interface InterviewQuestion {
  id: string;
  category: string;
  text: string;
}

export interface InterviewQuestionsResponse {
  questions: InterviewQuestion[];
}

export interface InterviewEvaluateRequest {
  question_id: string;
  answer: string;
}

export interface InterviewDimensions {
  content: number;
  structure: number;
  authenticity: number;
  impact: number;
}

export interface InterviewEvaluateResponse {
  question_id: string;
  question_text: string;
  overall_score: number;
  dimensions: InterviewDimensions;
  strengths: string[];
  improvements: string[];
  rewrite_suggestion: string;
  coins_spent: number;
  remaining_balance: number;
}

export interface ExtracurricularRequest {
  interests: string;
  major: string;
  hours_per_week?: number;
  budget?: "none" | "low" | "medium" | "high";
  country?: string;
  grade?: string;
}

export interface ExtracurricularProject {
  title: string;
  summary: string;
  impact: string;
  steps: string[];
  resources: string[];
  timeline_days: number;
  difficulty: "easy" | "medium" | "hard";
}

export interface ExtracurricularResponse {
  projects: ExtracurricularProject[];
  positioning_tip: string;
  coins_spent: number;
  remaining_balance: number;
}
