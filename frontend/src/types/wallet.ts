export interface Transaction {
  id: number;
  amount: number;
  reason: string;
  external_id: string | null;
  created_at: string;
}

export interface WalletSummary {
  coin_balance: number;
  total_earned: number;
  total_spent: number;
  transaction_count: number;
}

export interface TransactionListResponse {
  items: Transaction[];
  total: number;
  limit: number;
  offset: number;
}