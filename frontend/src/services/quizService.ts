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
  selected_index: number;
  elapsed_ms: number;
}

export interface QuizSubmitResponse {
  is_correct: boolean;
  correct_index: number;
  explanation: string;
  reward_granted: number;
  is_winner: boolean;
  new_balance: number;
}

export const quizService = {
  async getDaily(): Promise<QuizQuestionPublic> {
    const { data } = await api.get<QuizQuestionPublic>("/quiz/daily");
    return data;
  },
  async submit(payload: QuizSubmitRequest): Promise<QuizSubmitResponse> {
    const { data } = await api.post<QuizSubmitResponse>("/quiz/submit", payload);
    return data;
  },
};