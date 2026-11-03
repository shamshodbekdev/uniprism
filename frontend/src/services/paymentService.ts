import api from "./api";
import type {
  PaymentRequestList,
  PaymentRequestPublic,
  UploadResponse,
} from "@/types/payment";

export const paymentService = {
  async uploadReceipt(file: File): Promise<UploadResponse> {
    const form = new FormData();
    form.append("file", file);
    const { data } = await api.post<UploadResponse>("/upload/receipt", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async createRequest(package_id: string, receipt_url: string): Promise<PaymentRequestPublic> {
    const { data } = await api.post<PaymentRequestPublic>("/payment", {
      package_id,
      receipt_url,
    });
    return data;
  },

  async listMyRequests(limit = 20, offset = 0): Promise<PaymentRequestList> {
    const { data } = await api.get<PaymentRequestList>("/payment/my", {
      params: { limit, offset },
    });
    return data;
  },
};