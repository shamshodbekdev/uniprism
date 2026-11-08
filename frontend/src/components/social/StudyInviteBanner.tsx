import { useCallback, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";

import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { Avatar } from "@/components/social/PostCallModal";
import { studyRoomService, type StudyInvite } from "@/services/studyRooms";
import { usePolling } from "@/hooks/usePolling";
import { telegram } from "@/lib/telegram";
import { ROUTES } from "@/lib/constants";

const POLL_MS = 10_000;

/**
 * App-wide "X invited you to a Study Room" banner.
 *
 * The Telegram message lands in the bot chat, which is easy to miss while the
 * Mini App is open — so any page polls for invites too. The Study Together
 * page lists invites itself, so the banner hides there.
 */
export function StudyInviteBanner() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const onStudyPage = pathname.startsWith(ROUTES.LIVE_CHAT);
  const [invite, setInvite] = useState<StudyInvite | null>(null);
  const seen = useRef<Set<string>>(new Set());

  const poll = useCallback(async () => {
    try {
      const list = await studyRoomService.listInvites();
      const next = list.find((i) => !seen.current.has(i.room_id)) ?? null;
      setInvite((cur) => {
        if (next && next.room_id !== cur?.room_id) telegram.hapticNotify("success");
        return next;
      });
    } catch {
      /* offline / logged out — try again next tick */
    }
  }, []);
  usePolling(poll, POLL_MS, !onStudyPage);

  const close = (roomId: string) => {
    seen.current.add(roomId);
    setInvite(null);
  };

  const join = (inv: StudyInvite) => {
    close(inv.room_id);
    // Camera/mic must be requested from a tap on the Study page itself.
    navigate(`${ROUTES.LIVE_CHAT}?room=${inv.room_id}`);
  };

  const dismiss = (inv: StudyInvite) => {
    close(inv.room_id);
    studyRoomService.dismissInvite(inv.room_id).catch(() => {});
  };

  const shown = !onStudyPage ? invite : null;

  return (
    <AnimatePresence>
      {shown && (
        <motion.div
          key={shown.room_id}
          initial={{ opacity: 0, y: -16 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -16 }}
          role="alert"
          aria-label="Study room invite"
          className="fixed inset-x-3 top-[calc(env(safe-area-inset-top)+4.25rem)] z-[55] mx-auto flex max-w-md items-center gap-3 rounded-2xl border border-gold/60 bg-surface-elevated p-3 shadow-accent-lg"
        >
          <Avatar name={shown.from_name} photoUrl={shown.from_photo_url} size="sm" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-content-primary">
              {shown.from_name} invited you to a Study Room
            </p>
            <p className="text-[11px] text-content-muted">
              {shown.participants}/{shown.max_participants} studying now
            </p>
          </div>
          <Button size="sm" onClick={() => join(shown)} className="shrink-0">
            Join
          </Button>
          <button
            type="button"
            onClick={() => dismiss(shown)}
            aria-label="Dismiss invite"
            className="shrink-0 rounded-lg p-1 text-content-faint hover:text-content-primary"
          >
            <Icon name="close" size={16} />
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
