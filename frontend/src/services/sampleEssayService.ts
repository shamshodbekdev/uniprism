import api from "./api";
import type {
  SampleEssayDetail,
  SampleEssayListResponse,
} from "@/types/sampleEssay";

interface ListParams {
  category?: string;
  university?: string;
  search?: string;
  offset?: number;
  limit?: number;
}

export const sampleEssayService = {
  async list(params: ListParams = {}): Promise<SampleEssayListResponse> {
    const { data } = await api.get<SampleEssayListResponse>("/sample-essays", {
      params,
    });
    return data;
  },

  async getById(id: number): Promise<SampleEssayDetail> {
    const { data } = await api.get<SampleEssayDetail>(`/sample-essays/${id}`);
    return data;
  },

  async categories(): Promise<string[]> {
    const { data } = await api.get<string[]>("/sample-essays/categories");
    return data;
  },

  async universities(): Promise<string[]> {
    const { data } = await api.get<string[]>("/sample-essays/universities");
    return data;
  },
};