export interface SampleEssayListItem {
  id: number;
  title: string;
  author_name: string;
  university: string;
  avatar_url: string | null;
  category: string;
  tags: string[];
  word_count: number;
  view_count: number;
}

export interface SampleEssayDetail extends SampleEssayListItem {
  content: string;
  analysis: string;
  ai_strengths: string[];
  created_at: string;
}

export interface SampleEssayListResponse {
  items: SampleEssayListItem[];
  total: number;
  offset: number;
  limit: number;
}