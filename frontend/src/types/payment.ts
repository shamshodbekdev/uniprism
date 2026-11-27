export interface PaymentRequestPublic {
  id: number;
  package_id: string;
  amount_som: number;
  coins: number;
  receipt_url: string;
  status: "PENDING" | "APPROVED" | "REJECTED";
  admin_note: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaymentRequestList {
  items: PaymentRequestPublic[];
  total: number;
  limit: number;
  offset: number;
}

export interface UploadResponse {
  url: string;
  size: number;
  filename: string;
}

export interface CoinPackage {
  id: "pack_10" | "pack_50" | "pack_100" | "premium_40k" | "vip_75k";
  coins: number;
  price: number;
  label: string;
  tier: "starter" | "pro" | "max" | "premium" | "vip";
  bestseller?: boolean;
}

export type Plan = "free" | "premium" | "vip";

/** payment_requests.package_id of plan purchases (backend PREMIUM_PACKAGE / VIP_PACKAGE). */
export const PREMIUM_PACKAGE_ID = "premium_40k";
export const VIP_PACKAGE_ID = "vip_75k";

/** Package -> plan it buys; "premium_month" is the first Premium release's id. */
export function planForPackage(id: string): Exclude<Plan, "free"> | null {
  if (id === VIP_PACKAGE_ID) return "vip";
  if (id === PREMIUM_PACKAGE_ID || id === "premium_month") return "premium";
  return null;
}

// Keep in sync with backend PREMIUM_PRICE_SOM / VIP_PRICE_SOM / PLAN_DAYS (core/constants.py).
export const PLAN_PRICES = { premium: 40_000, vip: 75_000 } as const;
export const PLAN_DAYS = 30;
