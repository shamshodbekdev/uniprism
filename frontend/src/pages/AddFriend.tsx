import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { Icon, type IconName } from "@/components/icons";
import { Avatar } from "@/components/social/PostCallModal";
import { socialService } from "@/services/social";
import { useUserStore } from "@/store/userStore";
import { telegram } from "@/lib/telegram";
import { ROUTES } from "@/lib/constants";
import type { QrFriendResult } from "@/types/social";

type State =
  | { kind: "loading" }
  | { kind: "done"; result: QrFriendResult }
  | { kind: "error"; title: string; message: string };

function errorState(err: unknown, isSelf: boolean): State {
  const status = (err as { status?: number }).status;
  if (isSelf || status === 400) {
    return {
      kind: "error",
      title: "That's your own code",
      message: "Share your QR code with a friend so they can add you.",
    };
  }
  if (status === 404) {
    return {
      kind: "error",
      title: "User not found",
      message: "This QR code doesn't belong to a UniPrism student.",
    };
  }
  if (status === 429) {
    return {
      kind: "error",
      title: "Slow down",
      message: "You've sent a lot of friend requests. Try again later.",
    };
  }
  return {
    kind: "error",
    title: "Something went wrong",
    message: (err as Error).message || "Check your connection and try again.",
  };
}

export default function AddFriend() {
  const { telegram_id } = useParams<{ telegram_id: string }>();
  const navigate = useNavigate();
  const me = useUserStore((s) => s.user);
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const sentFor = useRef<string | null>(null);

  const targetId = Number(telegram_id);
  const valid = /^\d{1,20}$/.test(telegram_id ?? "") && Number.isSafeInteger(targetId) && targetId > 0;

  useEffect(() => {
    // StrictMode mounts twice in dev — send the request once per id/attempt.
    const key = `${telegram_id}:${attempt}`;
    if (sentFor.current === key) return;
    sentFor.current = key;

    if (!valid) {
      setState({ kind: "error", title: "Invalid QR code", message: "This link isn't a UniPrism friend code." });
      return;
    }
    if (me && me.telegram_id === targetId) {
      setState(errorState(null, true));
      return;
    }
    setState({ kind: "loading" });
    socialService
      .addFriendByQr(targetId)
      .then((result) => {
        telegram.hapticNotify("success");
        setState({ kind: "done", result });
      })
      .catch((err: unknown) => {
        telegram.hapticNotify("error");
        setState(errorState(err, false));
      });
  }, [telegram_id, attempt, valid, targetId, me]);

  const done = state.kind === "done" ? state.result : null;
  const icon: IconName =
    state.kind === "error" ? "warning" : done?.friendship === "friends" ? "user-check" : "user-plus";

  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="w-full"
      >
        <Card variant="glow">
          <div className="flex flex-col items-center px-2 py-6 text-center">
            {state.kind === "loading" ? (
              <>
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-accent-soft">
                  <Spinner />
                </div>
                <h1 className="mt-4 text-lg font-bold text-content-primary">Sending friend request…</h1>
                <p className="mt-1 text-sm text-content-muted">Just a moment.</p>
              </>
            ) : (
              <>
                {done ? (
                  <div className="relative">
                    <div className="rounded-full bg-gold-gradient p-[2px]">
                      <div className="rounded-full bg-surface-primary p-0.5">
                        <Avatar name={done.user.display_name} photoUrl={done.user.photo_url} size="lg" />
                      </div>
                    </div>
                    <span className="absolute -bottom-1 -right-1 flex h-7 w-7 items-center justify-center rounded-full bg-accent text-white shadow-accent ring-2 ring-surface-primary">
                      <Icon name={icon} size={14} strokeWidth={2.25} />
                    </span>
                  </div>
                ) : (
                  <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-danger/10 text-danger">
                    <Icon name={icon} size={30} strokeWidth={1.75} />
                  </div>
                )}

                <h1 className="mt-4 text-lg font-bold text-content-primary">
                  {done ? done.message : state.kind === "error" ? state.title : ""}
                </h1>
                <p className="mt-1 max-w-xs text-sm text-content-muted">
                  {done
                    ? done.friendship === "friends"
                      ? `You and ${done.user.display_name} are friends. Say hi!`
                      : `${done.user.display_name} will see your request in their Friends tab.`
                    : state.kind === "error"
                      ? state.message
                      : ""}
                </p>

                <div className="mt-6 flex w-full flex-col gap-2">
                  {done?.friendship === "friends" ? (
                    <Button
                      fullWidth
                      onClick={() => navigate(`${ROUTES.FRIENDS}?chat=${done.user.telegram_id}`)}
                      leftIcon={<Icon name="chat" size={16} />}
                    >
                      Send a Message
                    </Button>
                  ) : null}
                  <Button
                    fullWidth
                    variant={done?.friendship === "friends" ? "secondary" : "primary"}
                    onClick={() => navigate(ROUTES.FRIENDS)}
                    leftIcon={<Icon name="users" size={16} />}
                  >
                    Go to My Friends
                  </Button>
                  {state.kind === "error" && valid && state.title === "Something went wrong" && (
                    <Button fullWidth variant="ghost" onClick={() => setAttempt((n) => n + 1)}>
                      Try Again
                    </Button>
                  )}
                </div>
              </>
            )}
          </div>
        </Card>
      </motion.div>
    </div>
  );
}
