import api from "./api";

export const STUDY_ROOM_CAPACITY = 4;

export interface StudySession {
  token: string;
  url: string;
  room: string;
  identity: string;
  name: string;
  max_participants: number;
}

export interface StudyInvite {
  room_id: string;
  from_id: number;
  from_name: string;
  from_photo_url: string | null;
  ts: number;
  participants: number;
  max_participants: number;
}

export interface InviteResult {
  message: string;
  notified: boolean;
}

export type JoinMode = { roomId: string } | { newRoom: true } | { quickMatch: true };

const BASE = "/live-chat";

export const studyRoomService = {
  /** Token for a specific room (invite), a fresh private room, or an open public room. */
  getToken: (mode: JoinMode) =>
    api
      .get<StudySession>(`${BASE}/token`, {
        params: "roomId" in mode ? { room_id: mode.roomId } : "newRoom" in mode ? { new: true } : {},
      })
      .then((r) => r.data),

  invite: (roomId: string, friendId: number) =>
    api.post<InviteResult>(`${BASE}/rooms/${roomId}/invite`, { friend_id: friendId }).then((r) => r.data),

  listInvites: () => api.get<StudyInvite[]>(`${BASE}/invites`).then((r) => r.data),

  dismissInvite: (roomId: string) => api.delete(`${BASE}/invites/${roomId}`).then(() => undefined),
};

export const STUDY_ROOM_ID_RE = /^study-[a-f0-9]{12}$/;
