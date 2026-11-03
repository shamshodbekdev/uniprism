import api from "./api";
import type {
  ExtracurricularRequest,
  ExtracurricularResponse,
} from "@/types";

export const extracurricularService = {
  async design(
    payload: ExtracurricularRequest,
  ): Promise<ExtracurricularResponse> {
    const { data } = await api.post<ExtracurricularResponse>(
      "/extracurricular/design",
      payload,
    );
    return data;
  },
};