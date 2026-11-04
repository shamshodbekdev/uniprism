import api from "./api";

export interface University {
  id: number;
  qs_rank: number | null;
  name: string;
  country: string;
  city: string | null;
  founded: number | null;
  type: string | null;
  fields: string | null;
  famous_for: string | null;
  admission_requirements: string | null;
  language_requirements: string | null;
  tuition: string | null;
  financial_aid: string | null;
  international_opportunities: string | null;
  additional: string | null;
  website: string | null;
  images: string[];
  logo_url: string | null;
  description: string | null;
}

export interface Portfolio {
  id: number;
  university_id: number;
  student_name: string;
  avatar_url: string | null;
  major: string;
  degree_level: string;
  graduation_year: number | null;
  gpa: number | null;
  sat_total: number | null;
  ielts: number | null;
  toefl: number | null;
  extracurriculars: string[];
  awards: string[];
  essay_excerpt: string | null;
  advice: string | null;
  scholarship_name: string | null;
  scholarship_amount: number | null;
}

interface UniversityListResponse {
  universities: University[];
  total: number;
  page: number;
  page_size: number;
}

interface PortfolioListResponse {
  portfolios: Portfolio[];
  total: number;
}

export const scholarshipService = {
  async listUniversities(params: {
    page?: number;
    page_size?: number;
    country?: string;
    search?: string;
  }): Promise<UniversityListResponse> {
    const { data } = await api.get<UniversityListResponse>("/scholarship/universities", {
      params,
    });
    return data;
  },

  async getUniversity(id: number): Promise<University> {
    const { data } = await api.get<University>(`/scholarship/universities/${id}`);
    return data;
  },

  async listPortfolios(universityId: number): Promise<PortfolioListResponse> {
    const { data } = await api.get<PortfolioListResponse>(
      `/scholarship/universities/${universityId}/portfolios`
    );
    return data;
  },

  async match(payload: {
    level: string;
    gpa: number;
    ielts?: number | null;
    sat_total?: number | null;
    field?: string;
  }) {
    const { data } = await api.post("/scholarship/match", payload);
    return data;
  },
};