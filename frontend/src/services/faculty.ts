import api from "./api";
import type {
  FacultySearchRequest,
  FacultySearchResponse,
} from "@/types";

export const FACULTY_SEARCH_TIMEOUT_MS = 120_000;

/**
 * Faculty Connect — find professors and generate cold emails.
 */
export const facultyService = {
  /**
   * Search professors by topic and generate personalized emails.
   * Finding professors + drafting emails with AI can take up to ~1 minute,
   * so this request gets a longer timeout than the API default (60 s).
   */
  async search(payload: FacultySearchRequest): Promise<FacultySearchResponse> {
    const { data } = await api.post<FacultySearchResponse>(
      "/faculty/search",
      payload,
      { timeout: FACULTY_SEARCH_TIMEOUT_MS },
    );
    return data;
  },
};
