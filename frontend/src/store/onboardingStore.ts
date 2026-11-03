import { create } from "zustand";
import { persist } from "zustand/middleware";

interface OnboardingState {
  hasCompleted: boolean;
  complete: () => void;
  reset: () => void;
}

export const useOnboardingStore = create<OnboardingState>()(
  persist(
    (set) => ({
      hasCompleted: false,
      complete: () => set({ hasCompleted: true }),
      reset: () => set({ hasCompleted: false }),
    }),
    { name: "uniprism-onboarding" },
  ),
);