import api from "./api";
import type {
  Conversation,
  DirectMessage,
  Friend,
  FriendRequests,
  FriendshipResult,
  MessageThread,
  RatingResult,
  SocialProfile,
  UnreadSummary,
} from "@/types/social";

const BASE = "/social";

export const socialService = {
  getProfile: (userId: number) =>
    api.get<SocialProfile>(`${BASE}/users/${userId}`).then((r) => r.data),

  getUnread: () => api.get<UnreadSummary>(`${BASE}/unread`).then((r) => r.data),

  rate: (ratedId: number, score: number) =>
    api.post<RatingResult>(`${BASE}/ratings`, { rated_id: ratedId, score }).then((r) => r.data),

  // Friends
  listFriends: () => api.get<Friend[]>(`${BASE}/friends`).then((r) => r.data),
  listRequests: () => api.get<FriendRequests>(`${BASE}/friends/requests`).then((r) => r.data),
  addFriend: (friendId: number) =>
    api.post<FriendshipResult>(`${BASE}/friends`, { friend_id: friendId }).then((r) => r.data),
  acceptFriend: (userId: number) =>
    api.post<FriendshipResult>(`${BASE}/friends/${userId}/accept`).then((r) => r.data),
  removeFriend: (userId: number) =>
    api.delete<FriendshipResult>(`${BASE}/friends/${userId}`).then((r) => r.data),

  // Direct messages
  listConversations: () => api.get<Conversation[]>(`${BASE}/conversations`).then((r) => r.data),
  getThread: (userId: number, opts: { limit?: number; beforeId?: number } = {}) =>
    api
      .get<MessageThread>(`${BASE}/conversations/${userId}`, {
        params: { limit: opts.limit ?? 50, before_id: opts.beforeId },
      })
      .then((r) => r.data),
  sendMessage: (userId: number, text: string) =>
    api.post<DirectMessage>(`${BASE}/conversations/${userId}/messages`, { text }).then((r) => r.data),
  markRead: (userId: number) =>
    api.post<{ marked: number }>(`${BASE}/conversations/${userId}/read`).then((r) => r.data),
};

/**
 * LiveKit identities are `${telegram_id}-${random}` (see backend live_chat.py).
 * Returns null for anything that doesn't look like ours.
 */
export function telegramIdFromIdentity(identity: string): number | null {
  const id = Number(identity.split("-")[0]);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}
