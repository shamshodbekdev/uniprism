import api from "./api";
import type { Quota, SectionId, SessionDetail, SessionSummary } from "@/lib/unispeak";

/** UniSpeak HTTP endpoints (the live session itself is a WebSocket, see useUniSpeakSession). */
export const unispeakService = {
  async quota(): Promise<Quota> {
    const { data } = await api.get<Quota>("/interview/speaking/quota");
    return data;
  },

  async sessions(params: { mode?: SectionId; limit?: number } = {}): Promise<SessionSummary[]> {
    const { data } = await api.get<{ sessions: SessionSummary[] }>("/interview/speaking/sessions", {
      params,
    });
    return data.sessions;
  },

  async session(id: number): Promise<SessionDetail> {
    const { data } = await api.get<SessionDetail>(`/interview/speaking/sessions/${id}`);
    return data;
  },

  /** Score a session whose live scoring failed (transcript only). */
  async evaluate(id: number): Promise<SessionDetail> {
    const { data } = await api.post<SessionDetail>(
      `/interview/speaking/sessions/${id}/evaluate`,
      {},
      { timeout: 120_000 },
    );
    return data;
  },
};

/** The API's `detail` message, if any (api.ts rejects with Error & {status, detail}). */
export function apiErrorMessage(err: unknown, fallback: string): string {
  const detail = (err as { detail?: unknown } | null)?.detail;
  return typeof detail === "string" && detail ? detail : fallback;
}

export function apiErrorStatus(err: unknown): number | undefined {
  return (err as { status?: number } | null)?.status;
}
