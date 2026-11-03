import api from "./api";
import type {
  TransactionListResponse,
  WalletSummary,
} from "@/types/wallet";

export const walletService = {
  async getSummary(): Promise<WalletSummary> {
    const { data } = await api.get<WalletSummary>("/wallet");
    return data;
  },

  async listTransactions(limit = 50, offset = 0): Promise<TransactionListResponse> {
    const { data } = await api.get<TransactionListResponse>("/wallet/transactions", {
      params: { limit, offset },
    });
    return data;
  },
};