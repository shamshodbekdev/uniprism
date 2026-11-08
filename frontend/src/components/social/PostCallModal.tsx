import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";

import { Button } from "@/components/ui/Button";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { Icon, type IconName } from "@/components/icons";
import { useImageFallback } from "@/hooks/useImageFallback";
import { socialService } from "@/services/social";
import { useToastStore } from "@/store/toastStore";
import { ROUTES } from "@/lib/constants";
import type { CallPartner, FriendshipState, SocialProfile } from "@/types/social";

interface PostCallModalProps {
  /** People to rate, shown one after another. Empty → modal is hidden. */
  partners: CallPartner[];
  onClose: () => void;
  /** Heading override, e.g. "Rate Aziz" when opened from the Friends list. */
  title?: string;
  /** Called after any change (rating / friendship) so parents can refresh. */
  onChanged?: () => void;
}

const LABELS = ["Tap a star to rate", "Poor", "Fair", "Good", "Great", "Excellent"];

const FRIEND_BUTTON: Record<FriendshipState, { label: string; icon: IconName; disabled: boolean }> = {
  none: { label: "Add to Friends", icon: "user-plus", disabled: false },
  pending_incoming: { label: "Accept Request", icon: "user-plus", disabled: false },
  pending_outgoing: { label: "Request Sent", icon: "clock", disabled: true },
  friends: { label: "Friends", icon: "user-check", disabled: true },
};

export function PostCallModal({ partners, onClose, title, onChanged }: PostCallModalProps) {
  const [index, setIndex] = useState(0);
  const partner = partners[index];
  const isOpen = partner !== undefined;

  // Reset to the first partner whenever a new queue is shown.
  useEffect(() => setIndex(0), [partners]);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  const isLast = index >= partners.length - 1;
  const next = () => (isLast ? onClose() : setIndex((i) => i + 1));

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          key="post-call-backdrop"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 backdrop-blur-sm sm:items-center sm:px-6"
        >
          <motion.div
            initial={{ y: 48, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 48, opacity: 0 }}
            transition={{ type: "spring", stiffness: 320, damping: 30 }}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-labelledby="post-call-title"
            className="safe-bottom w-full max-w-sm overflow-hidden rounded-t-3xl border border-border bg-surface-primary shadow-xl sm:rounded-3xl"
          >
            <PartnerPanel
              // Remount per partner so stars / state reset cleanly.
              key={partner.telegramId}
              partner={partner}
              title={title}
              position={partners.length > 1 ? `${index + 1} of ${partners.length}` : null}
              isLast={isLast}
              onNext={next}
              onClose={onClose}
              onChanged={onChanged}
            />
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function PartnerPanel({
  partner,
  title,
  position,
  isLast,
  onNext,
  onClose,
  onChanged,
}: {
  partner: CallPartner;
  title?: string;
  position: string | null;
  isLast: boolean;
  onNext: () => void;
  onClose: () => void;
  onChanged?: () => void;
}) {
  const navigate = useNavigate();
  const showToast = useToastStore((s) => s.show);

  const [profile, setProfile] = useState<SocialProfile | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [selected, setSelected] = useState(0);
  const [hovered, setHovered] = useState(0);
  const [savedScore, setSavedScore] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [friendBusy, setFriendBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    socialService
      .getProfile(partner.telegramId)
      .then((p) => {
        if (!alive) return;
        setProfile(p);
        if (p.my_rating) {
          setSavedScore(p.my_rating);
          setSelected(p.my_rating);
        }
      })
      .catch(() => alive && setLoadError(true));
    return () => {
      alive = false;
    };
  }, [partner.telegramId]);

  const name = profile?.display_name ?? partner.name;
  const friendship: FriendshipState = profile?.friendship ?? "none";
  const display = hovered || selected;
  const dirty = selected > 0 && selected !== savedScore;

  const submitRating = useCallback(async (): Promise<boolean> => {
    if (!dirty) return true;
    setSubmitting(true);
    try {
      const res = await socialService.rate(partner.telegramId, selected);
      setSavedScore(res.my_rating);
      setProfile((p) =>
        p ? { ...p, rating_average: res.rating_average, rating_count: res.rating_count, my_rating: res.my_rating } : p,
      );
      showToast({ type: "success", title: "Rating saved", message: `You rated ${name} ${selected} of 5 stars.` });
      onChanged?.();
      return true;
    } catch (e) {
      showToast({ type: "error", title: "Could not save rating", message: (e as Error).message });
      return false;
    } finally {
      setSubmitting(false);
    }
  }, [dirty, partner.telegramId, selected, name, showToast, onChanged]);

  const handleFriend = async () => {
    setFriendBusy(true);
    try {
      const res =
        friendship === "pending_incoming"
          ? await socialService.acceptFriend(partner.telegramId)
          : await socialService.addFriend(partner.telegramId);
      setProfile((p) => (p ? { ...p, friendship: res.friendship } : p));
      showToast(
        res.friendship === "friends"
          ? { type: "success", title: "You're now friends", message: `${name} was added to your Friends.` }
          : { type: "success", title: "Friend request sent", message: `${name} will see it in their Friends tab.` },
      );
      onChanged?.();
    } catch (e) {
      showToast({ type: "error", title: "Could not add friend", message: (e as Error).message });
    } finally {
      setFriendBusy(false);
    }
  };

  const handleMessage = async () => {
    // Don't lose a rating the user picked but didn't submit.
    if (dirty && !(await submitRating())) return;
    onClose();
    navigate(`${ROUTES.FRIENDS}?chat=${partner.telegramId}`);
  };

  const handleNext = async () => {
    if (dirty && !(await submitRating())) return;
    onNext();
  };

  const friendBtn = FRIEND_BUTTON[friendship];

  return (
    <div className="p-5">
      {/* Grab handle (mobile sheet) */}
      <div className="mx-auto -mt-1 mb-4 h-1 w-10 rounded-full bg-border-strong sm:hidden" />

      <div className="flex items-start justify-between gap-2">
        <span className="rounded-full bg-accent-soft px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-accent">
          {title ? "Your rating" : position ? `Call ended · ${position}` : "Call ended"}
        </span>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="-mr-1 -mt-1 flex h-8 w-8 items-center justify-center rounded-lg text-content-faint transition-colors hover:bg-surface-subtle hover:text-content-primary"
        >
          <Icon name="close" size={18} strokeWidth={2.25} />
        </button>
      </div>

      {/* Partner */}
      <div className="mt-3 flex flex-col items-center text-center">
        <Avatar name={name} photoUrl={profile?.photo_url ?? partner.photoUrl} size="lg" />
        <h2 id="post-call-title" className="mt-3 text-lg font-bold text-content-primary">
          {title ?? `How was your chat with ${name}?`}
        </h2>
        <div className="mt-1 flex items-center gap-2 text-xs text-content-muted">
          {profile && profile.rating_count > 0 ? (
            <RatingBadge average={profile.rating_average} count={profile.rating_count} size="sm" />
          ) : (
            <span className="text-content-faint">{loadError ? "Profile unavailable" : "No ratings yet"}</span>
          )}
          {profile?.username && <span>@{profile.username}</span>}
        </div>
      </div>

      {/* Stars */}
      <p className="mt-5 text-center text-xs font-medium uppercase tracking-wider text-content-faint">
        Rate their behavior and knowledge
      </p>
      <div className="mt-2 flex items-center justify-center gap-1" onMouseLeave={() => setHovered(0)}>
        {[1, 2, 3, 4, 5].map((star) => {
          const active = star <= display;
          return (
            <motion.button
              key={star}
              type="button"
              whileTap={{ scale: 0.85 }}
              onMouseEnter={() => setHovered(star)}
              onClick={() => setSelected(star)}
              disabled={loadError}
              aria-label={`${star} star${star > 1 ? "s" : ""}`}
              aria-pressed={star === selected}
              className="flex h-12 w-12 items-center justify-center transition-transform hover:scale-110 disabled:opacity-40"
            >
              <Icon
                name={active ? "star-filled" : "star"}
                size={36}
                strokeWidth={1.5}
                className={`transition-colors duration-150 ${active ? "text-gold drop-shadow-sm" : "text-content-faint"}`}
              />
            </motion.button>
          );
        })}
      </div>
      <p className="mt-1 h-5 text-center text-sm font-semibold text-content-primary">{LABELS[display]}</p>

      <Button
        fullWidth
        className="mt-4"
        onClick={submitRating}
        disabled={!dirty || loadError}
        isLoading={submitting}
        leftIcon={
          <Icon name={savedScore && !dirty ? "success" : "star-filled"} size={16} strokeWidth={2} />
        }
      >
        {savedScore && !dirty ? "Rating Saved" : savedScore ? "Update Rating" : "Submit Rating"}
      </Button>

      {/* Keep in touch */}
      <div className="my-4 flex items-center gap-3">
        <span className="h-px flex-1 bg-border" />
        <span className="text-[10px] font-semibold uppercase tracking-widest text-content-faint">Keep in touch</span>
        <span className="h-px flex-1 bg-border" />
      </div>

      <div className="grid grid-cols-2 gap-2">
        <Button
          variant="secondary"
          onClick={handleMessage}
          disabled={loadError || submitting}
          leftIcon={<Icon name="chat" size={16} strokeWidth={1.75} className="text-accent" />}
        >
          Send Message
        </Button>
        <Button
          variant="secondary"
          onClick={handleFriend}
          isLoading={friendBusy}
          disabled={loadError || !profile || friendBtn.disabled}
          className={friendship === "friends" ? "!opacity-100 border-success/40 text-success" : ""}
          leftIcon={
            <Icon
              name={friendBtn.icon}
              size={16}
              strokeWidth={1.75}
              className={friendship === "friends" ? "text-success" : "text-accent"}
            />
          }
        >
          {friendBtn.label}
        </Button>
      </div>

      <button
        type="button"
        onClick={handleNext}
        className="mt-4 w-full py-1 text-center text-xs font-semibold text-content-muted transition-colors hover:text-content-primary"
      >
        {isLast ? (dirty ? "Save & Close" : "Done") : dirty ? "Save & Next" : "Skip to next"}
      </button>
    </div>
  );
}

/** Telegram photo when available, else the initial-letter avatar in brand colors. */
export function Avatar({
  name,
  photoUrl,
  size = "md",
  online,
}: {
  name: string;
  photoUrl?: string | null;
  size?: "xs" | "sm" | "md" | "lg";
  online?: boolean;
}) {
  const photo = useImageFallback(photoUrl);
  const letter = name.replace(/^@/, "").trim().charAt(0).toUpperCase() || "?";
  const dims =
    size === "lg"
      ? "h-16 w-16 text-2xl"
      : size === "sm"
        ? "h-9 w-9 text-sm"
        : size === "xs"
          ? "h-7 w-7 text-xs"
          : "h-12 w-12 text-lg";
  return (
    <div className="relative shrink-0">
      {photo.src ? (
        <img
          src={photo.src}
          alt=""
          onError={photo.onError}
          referrerPolicy="no-referrer"
          loading="lazy"
          className={`rounded-full bg-surface-subtle object-cover shadow-accent ${dims}`}
          aria-hidden
        />
      ) : (
        <div
          className={`flex items-center justify-center rounded-full bg-accent-gradient font-bold text-white shadow-accent ${dims}`}
          aria-hidden
        >
          {letter}
        </div>
      )}
      {online && (
        <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-surface-primary bg-success" />
      )}
    </div>
  );
}
