import api from "./api";
import type {
  MatchAssessmentRequest,
  MatchAssessmentResponse,
} from "@/types";

export const matchService = {
  async assess(
    payload: MatchAssessmentRequest,
  ): Promise<MatchAssessmentResponse> {
    const { data } = await api.post<MatchAssessmentResponse>(
      "/match/assess",
      payload,
    );
    return data;
  },
};