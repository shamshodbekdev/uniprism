import api from "./api";
import type {
  Conversation,
  DirectMessage,
  Friend,
  FriendQr,
  FriendRequests,
  FriendshipResult,
  MessageThread,
  QrFriendResult,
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

  // QR friend codes
  getMyQr: () => api.get<FriendQr>("/users/me/qr").then((r) => r.data),
  addFriendByQr: (telegramId: number) =>
    api.post<QrFriendResult>(`/users/add-friend/${telegramId}`).then((r) => r.data),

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

const FRIEND_CODE_RE = /^friend_(\d{1,20})$/;

/** telegram_id from a `friend_<id>` start payload, or null. */
export function telegramIdFromFriendCode(code: string | null | undefined): number | null {
  const m = (code ?? "").trim().match(FRIEND_CODE_RE);
  if (!m) return null;
  const id = Number(m[1]);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}

/**
 * Pull the telegram_id out of a scanned add-friend QR. Accepts both
 *   https://t.me/UniPrismBot?start=friend_123   (what QR codes encode now)
 *   https://uniprism.hosfer.com/add-friend/123  (direct Mini App link)
 * Returns null for anything else.
 */
export function telegramIdFromQr(text: string): number | null {
  const raw = text.trim();
  let url: URL;
  try {
    url = new URL(raw);
  } catch {
    return null;
  }
  const code = url.searchParams.get("start") ?? url.searchParams.get("startapp");
  if (code) return telegramIdFromFriendCode(code);
  const m = url.pathname.match(/\/add-friend\/(\d{1,20})\/?$/);
  if (!m) return null;
  const id = Number(m[1]);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}
