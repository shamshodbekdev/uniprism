export type ReferralStatus = "pending" | "completed";

export interface ReferredFriend {
  telegram_id: number;
  display_name: string;
  username: string | null;
  /** Telegram profile picture; null → default avatar. */
  photo_url: string | null;
  status: ReferralStatus;
  /** Coins the inviter received for this friend (0 while pending). */
  reward_amount: number;
  invited_at: string;
  completed_at: string | null;
}

export interface ReferralStats {
  referral_code: string;
  referral_link: string;
  share_text: string;
  coins_per_referral: number;
  coin_balance: number;
  channel_username: string;
  invited_count: number;
  completed_count: number;
  pending_count: number;
  total_earned: number;
  referrals: ReferredFriend[];
}

export interface ApplyReferralResponse {
  success: boolean;
  message: string;
  status: ReferralStatus;
  already_applied: boolean;
  inviter_id: number;
  inviter_name: string;
  reward_amount: number;
  reward_granted: number;
  channel_username: string;
}
