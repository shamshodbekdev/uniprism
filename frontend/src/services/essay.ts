import api from "./api";
import type {
  EssayAuditRequest,
  EssayAuditResponse,
  EssayHistoryResponse,
} from "@/types";

export const essayService = {
  async audit(payload: EssayAuditRequest): Promise<EssayAuditResponse> {
    const { data } = await api.post<EssayAuditResponse>("/essay/audit", payload);
    return data;
  },

  async history(limit = 20): Promise<EssayHistoryResponse> {
    const { data } = await api.get<EssayHistoryResponse>("/essay/history", {
      params: { limit },
    });
    return data;
  },
};