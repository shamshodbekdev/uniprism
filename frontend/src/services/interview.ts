import api from "./api";
import type {
  InterviewEvaluateRequest,
  InterviewEvaluateResponse,
  InterviewQuestionsResponse,
} from "@/types";

export const interviewService = {
  async getQuestions(category = "any", limit = 5): Promise<InterviewQuestionsResponse> {
    const { data } = await api.get<InterviewQuestionsResponse>(
      "/interview/questions",
      { params: { category, limit } },
    );
    return data;
  },

  async evaluate(
    payload: InterviewEvaluateRequest,
  ): Promise<InterviewEvaluateResponse> {
    const { data } = await api.post<InterviewEvaluateResponse>(
      "/interview/evaluate",
      payload,
    );
    return data;
  },
};