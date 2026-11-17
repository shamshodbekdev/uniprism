import { useState } from "react";
import { motion } from "framer-motion";

import { Button } from "./Button";
import { Icon } from "@/components/icons";
import { useRatingStore } from "@/store/ratingStore";
import { useToastStore } from "@/store/toastStore";

interface RatingModalProps {
  userId: string;
  userName: string;
  onClose: () => void;
}

const LABELS = ["", "Poor", "Fair", "Good", "Great", "Excellent"];

export function RatingModal({ userId, userName, onClose }: RatingModalProps) {
  const [selected, setSelected] = useState(0);
  const [hovered, setHovered] = useState(0);
  const { rate, hasRated } = useRatingStore();
  const showToast = useToastStore((s) => s.show);

  const alreadyRated = hasRated(userId);
  const displayScore = hovered || selected;

  const submit = () => {
    if (selected === 0) return;
    rate(userId, selected);
    showToast({
      type: "success",
      title: "Rating submitted",
      message: `You rated ${userName} ${selected}/5 stars`,
    });
    onClose();
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-6 backdrop-blur-sm"
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        transition={{ type: "spring", stiffness: 320, damping: 25 }}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-sm rounded-2xl border border-border bg-surface-primary p-5"
      >
        <div className="flex flex-col items-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gold-soft text-gold">
            <Icon name="star-filled" size={24} />
          </div>
          <h2 className="mt-3 text-base font-bold text-content-primary">
            Rate {userName}
          </h2>
          <p className="mt-1 text-center text-xs text-content-muted">
            Based on behavior and knowledge
          </p>
        </div>

        {/* Stars */}
        <div className="mt-5 flex items-center justify-center gap-1.5">
          {[1, 2, 3, 4, 5].map((star) => {
            const active = star <= displayScore;
            return (
              <button
                key={star}
                type="button"
                onMouseEnter={() => setHovered(star)}
                onMouseLeave={() => setHovered(0)}
                onClick={() => setSelected(star)}
                disabled={alreadyRated}
                aria-label={`${star} star${star > 1 ? "s" : ""}`}
                className="flex h-11 w-11 items-center justify-center transition-transform hover:scale-110 active:scale-95 disabled:cursor-not-allowed disabled:hover:scale-100"
              >
                <Icon
                  name={active ? "star-filled" : "star"}
                  size={32}
                  strokeWidth={1.5}
                  className={`transition-colors ${
                    active ? "text-gold" : "text-content-faint"
                  }`}
                />
              </button>
            );
          })}
        </div>

        <p className="mt-3 text-center text-sm font-medium text-content-primary">
          {selected === 0
            ? "Tap a star to rate"
            : LABELS[selected]}
        </p>

        {alreadyRated && (
          <div className="mt-2 flex items-center justify-center gap-1 text-xs text-warning">
            <Icon name="warning" size={12} />
            You have already rated this user
          </div>
        )}

        <div className="mt-5 flex gap-2">
          <Button variant="secondary" fullWidth onClick={onClose}>
            Cancel
          </Button>
          <Button
            fullWidth
            disabled={selected === 0 || alreadyRated}
            onClick={submit}
            leftIcon={<Icon name="check" size={14} strokeWidth={2.5} />}
          >
            Submit
          </Button>
        </div>
      </motion.div>
    </motion.div>
  );
}
