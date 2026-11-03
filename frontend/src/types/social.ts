export type FriendshipState = "none" | "friends" | "pending_outgoing" | "pending_incoming";

export interface UserCard {
  telegram_id: number;
  display_name: string;
  username: string | null;
  /** Telegram profile picture; null → default avatar. */
  photo_url: string | null;
  rating_average: number;
  rating_count: number;
}

export interface SocialProfile extends UserCard {
  friendship: FriendshipState;
  my_rating: number | null;
}

export interface RatingResult {
  rated_id: number;
  my_rating: number;
  rating_average: number;
  rating_count: number;
}

export interface FriendshipResult {
  user_id: number;
  friendship: FriendshipState;
}

export interface Friend {
  user: UserCard;
  since: string;
  unread_count: number;
}

export interface FriendRequest {
  user: UserCard;
  created_at: string;
}

export interface FriendRequests {
  incoming: FriendRequest[];
  outgoing: FriendRequest[];
}

export interface DirectMessage {
  id: number;
  sender_id: number;
  receiver_id: number;
  text: string;
  is_read: boolean;
  read_at: string | null;
  timestamp: string;
}

export interface MessageThread {
  user: SocialProfile;
  messages: DirectMessage[];
  has_more: boolean;
}

export interface Conversation {
  user: UserCard;
  is_friend: boolean;
  last_message: DirectMessage;
  unread_count: number;
}

export interface UnreadSummary {
  messages: number;
  friend_requests: number;
}

/** Someone met in a Live Chat call — identity comes from the LiveKit participant. */
export interface CallPartner {
  telegramId: number;
  name: string;
  photoUrl?: string | null;
}
