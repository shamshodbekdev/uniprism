import api from "./api";
import type { ChatRequest, ChatResponse } from "@/types";

export const chatService = {
  async send(payload: ChatRequest): Promise<ChatResponse> {
    const { data } = await api.post<ChatResponse>("/chat/message", payload);
    return data;
  },
};