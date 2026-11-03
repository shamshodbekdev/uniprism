import api from "./api";
import type {
  ScholarshipMatchRequest,
  ScholarshipMatchResponse,
} from "@/types";

export const scholarshipService = {
  async match(
    payload: ScholarshipMatchRequest,
  ): Promise<ScholarshipMatchResponse> {
    const { data } = await api.post<ScholarshipMatchResponse>(
      "/scholarship/match",
      payload,
    );
    return data;
  },
};