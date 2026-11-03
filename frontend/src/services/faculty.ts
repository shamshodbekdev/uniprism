import api from "./api";
import type {
  FacultySearchRequest,
  FacultySearchResponse,
} from "@/types";

/**
 * Faculty Connect — find professors and generate cold emails.
 */
export const facultyService = {
  /**
   * Search professors by topic and generate personalized emails.
   * Costs 30 coins per search (backend).
   */
  async search(payload: FacultySearchRequest): Promise<FacultySearchResponse> {
    const { data } = await api.post<FacultySearchResponse>(
      "/faculty/search",
      payload,
    );
    return data;
  },
};