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
  id: "pack_10" | "pack_50" | "pack_100";
  coins: number;
  price: number;
  label: string;
  tier: "starter" | "pro" | "max";
  bestseller?: boolean;
}