import api from "./api";

export interface QuizQuestionPublic {
  id: number;
  category: string;
  question: string;
  options: string[];
  published_at: string;
  seconds_remaining: number;
  seconds_total: number;
}

export interface QuizSubmitRequest {
  question_id: number;
  /** -1 = time ran out */
  selected_index: number;
  elapsed_ms: number;
}

export interface QuizSubmitResponse {
  is_correct: boolean;
  correct_index: number;
  explanation: string;
  reward_granted: number;
  is_winner: boolean;
  timed_out: boolean;
  elapsed_ms: number;
  new_balance: number;
  next_available_at: string;
}

export interface QuizCooldown {
  message: string;
  next_available_at: string;
  seconds_remaining: number;
}

export interface QuizStatus {
  can_play: boolean;
  next_available_at: string | null;
  seconds_remaining: number;
}

export type LeaderboardPeriod = "today" | "all";

export interface QuizLeaderboardEntry {
  rank: number;
  telegram_id: number;
  username: string | null;
  full_name: string | null;
  photo_url: string | null;
  category: string | null;
  elapsed_ms: number;
  reward_granted: number;
}

export interface QuizLeaderboardResponse {
  question_id: number | null;
  period: LeaderboardPeriod;
  entries: QuizLeaderboardEntry[];
}

export class QuizCooldownError extends Error {
  cooldown: QuizCooldown;
  constructor(cooldown: QuizCooldown) {
    super(cooldown.message);
    this.name = "QuizCooldownError";
    this.cooldown = cooldown;
  }
}

type ApiError = Error & { status?: number; detail?: unknown };

/** The api interceptor rejects with Error + {status, detail}; map 429 → QuizCooldownError. */
function rethrow(err: unknown): never {
  const e = err as ApiError;
  if (
    e?.status === 429 &&
    e.detail &&
    typeof e.detail === "object" &&
    "next_available_at" in e.detail
  ) {
    throw new QuizCooldownError(e.detail as QuizCooldown);
  }
  throw err;
}

export const quizService = {
  async getStatus(): Promise<QuizStatus> {
    const { data } = await api.get<QuizStatus>("/quiz/status");
    return data;
  },

  async getDaily(): Promise<QuizQuestionPublic> {
    try {
      const { data } = await api.get<QuizQuestionPublic>("/quiz/daily");
      return data;
    } catch (err) {
      rethrow(err);
    }
  },

  async submit(payload: QuizSubmitRequest): Promise<QuizSubmitResponse> {
    try {
      const { data } = await api.post<QuizSubmitResponse>("/quiz/submit", payload);
      return data;
    } catch (err) {
      rethrow(err);
    }
  },

  async getLeaderboard(period: LeaderboardPeriod = "all", limit = 10): Promise<QuizLeaderboardResponse> {
    const { data } = await api.get<QuizLeaderboardResponse>("/quiz/leaderboard", {
      params: { period, limit },
    });
    return data;
  },
};
