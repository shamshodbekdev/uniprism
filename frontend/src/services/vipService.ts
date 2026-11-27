import api from "./api";
import type { SampleEssayDetail, SampleEssayListItem } from "@/types/sampleEssay";

/** backend app/api/v1/endpoints/vip.py */
export interface VipStatus {
  is_vip: boolean;
  plan: "free" | "premium" | "vip";
  expires_at: string | null;
  support_url: string | null;
  mentor_scenario: string;
  early_access: string[];
}

export interface VipCueCard {
  id: string;
  topic: string;
  points: string[];
  explain: string;
  plan: string[];
  phrases: string[];
  part3: string[];
}

export interface VipMaterials {
  cue_cards: VipCueCard[];
  essays: SampleEssayListItem[];
}

export const vipService = {
  async status(): Promise<VipStatus> {
    const { data } = await api.get<VipStatus>("/vip");
    return data;
  },
  async materials(): Promise<VipMaterials> {
    const { data } = await api.get<VipMaterials>("/vip/materials");
    return data;
  },
  async essay(id: number): Promise<SampleEssayDetail> {
    const { data } = await api.get<SampleEssayDetail>(`/vip/essays/${id}`);
    return data;
  },
};
