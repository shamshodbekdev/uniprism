import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface Rating {
  userId: string;
  average: number;
  count: number;
}

interface RatingState {
  // userId → Rating
  ratings: Record<string, Rating>;
  // userId → list of people who rated
  myRatings: Record<string, number[]>; // target userId → array of scores

  rate: (targetUserId: string, score: number) => void;
  getRating: (userId: string) => Rating | null;
  hasRated: (targetUserId: string) => boolean;
  reset: () => void;
}

export const useRatingStore = create<RatingState>()(
  persist(
    (set, get) => ({
      ratings: {
        // Pre-seeded ratings for mock friends
        aziz_k: { userId: "aziz_k", average: 4.8, count: 24 },
        malika_y: { userId: "malika_y", average: 4.5, count: 18 },
        bek_92: { userId: "bek_92", average: 5.0, count: 12 },
      },
      myRatings: {},

      rate: (targetUserId, score) => {
        if (score < 1 || score > 5) return;

        set((state) => {
          const existing = state.ratings[targetUserId] ?? {
            userId: targetUserId,
            average: 0,
            count: 0,
          };

          // Compute new average
          const newCount = existing.count + 1;
          const newAverage =
            (existing.average * existing.count + score) / newCount;

          return {
            ratings: {
              ...state.ratings,
              [targetUserId]: {
                userId: targetUserId,
                average: Math.round(newAverage * 10) / 10,
                count: newCount,
              },
            },
            myRatings: {
              ...state.myRatings,
              [targetUserId]: [
                ...(state.myRatings[targetUserId] ?? []),
                score,
              ],
            },
          };
        });
      },

      getRating: (userId) => get().ratings[userId] ?? null,

      hasRated: (targetUserId) =>
        (get().myRatings[targetUserId]?.length ?? 0) > 0,

      reset: () => set({ ratings: {}, myRatings: {} }),
    }),
    { name: "uniprism-ratings" },
  ),
);
