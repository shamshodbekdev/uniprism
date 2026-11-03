import api from "./api";
import type { User, UserSettingsUpdate } from "@/types";

/** PATCH /users/me — partial update of name and notification preferences. */
export async function updateMe(payload: UserSettingsUpdate): Promise<User> {
  const { data } = await api.patch<User>("/users/me", payload);
  return data;
}

/** DELETE /users/me — permanently deletes the account. Irreversible. */
export async function deleteMe(): Promise<void> {
  await api.delete("/users/me", { data: { confirm: "DELETE" } });
}
