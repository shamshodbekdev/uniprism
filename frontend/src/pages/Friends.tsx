import { type ReactNode, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { Icon, type IconName } from "@/components/icons";
import { Avatar, PostCallModal } from "@/components/social/PostCallModal";
import { MyQrModal } from "@/components/social/MyQrModal";
import { socialService, telegramIdFromQr } from "@/services/social";
import { useUserStore } from "@/store/userStore";
import { telegram } from "@/lib/telegram";
import { usePolling } from "@/hooks/usePolling";
import { useToastStore } from "@/store/toastStore";
import { ROUTES } from "@/lib/constants";
import { formatRelative, truncate } from "@/lib/format";
import type {
  CallPartner,
  Conversation,
  DirectMessage,
  Friend,
  FriendRequests,
  SocialProfile,
  UserCard,
} from "@/types/social";

type Tab = "friends" | "messages" | "requests";

const LIST_POLL_MS = 8_000;
const THREAD_POLL_MS = 3_000;

export default function Friends() {
  const [params, setParams] = useSearchParams();
  const chatId = Number(params.get("chat")) || null;
  const tabParam = params.get("tab");
  const tab: Tab = tabParam === "messages" || tabParam === "requests" ? tabParam : "friends";

  const setTab = (t: Tab) => setParams(t === "friends" ? {} : { tab: t }, { replace: true });
  const openChat = (userId: number) => setParams({ chat: String(userId) });

  if (chatId) {
    return <ChatThread key={chatId} userId={chatId} onBack={() => setParams({ tab: "messages" }, { replace: true })} />;
  }
  return <FriendsHome tab={tab} setTab={setTab} openChat={openChat} />;
}

/* ================================================================== */
/* Home: Friends / Messages / Requests                                 */
/* ================================================================== */

function FriendsHome({
  tab,
  setTab,
  openChat,
}: {
  tab: Tab;
  setTab: (t: Tab) => void;
  openChat: (userId: number) => void;
}) {
  const navigate = useNavigate();
  const showToast = useToastStore((s) => s.show);

  const [friends, setFriends] = useState<Friend[] | null>(null);
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const [requests, setRequests] = useState<FriendRequests | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [search, setSearch] = useState("");
  const [rateTarget, setRateTarget] = useState<CallPartner[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [confirmRemove, setConfirmRemove] = useState<number | null>(null);
  const [qrOpen, setQrOpen] = useState(false);
  const [scanning, setScanning] = useState(false);
  const myId = useUserStore((s) => s.user?.telegram_id);

  const refresh = useCallback(async () => {
    try {
      const [f, c, r] = await Promise.all([
        socialService.listFriends(),
        socialService.listConversations(),
        socialService.listRequests(),
      ]);
      setFriends(f);
      setConversations(c);
      setRequests(r);
      setLoadError(false);
    } catch {
      setLoadError(true);
    }
  }, []);

  usePolling(refresh, LIST_POLL_MS);

  const unreadTotal = conversations?.reduce((n, c) => n + c.unread_count, 0) ?? 0;
  const incomingCount = requests?.incoming.length ?? 0;
  const loading = friends === null && !loadError;

  const filteredFriends = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!friends || !q) return friends ?? [];
    return friends.filter(
      (f) => f.user.display_name.toLowerCase().includes(q) || (f.user.username ?? "").toLowerCase().includes(q),
    );
  }, [friends, search]);

  const runAction = async (userId: number, action: () => Promise<unknown>, success: string) => {
    setBusyId(userId);
    try {
      await action();
      showToast({ type: "success", title: success });
      await refresh();
    } catch (e) {
      showToast({ type: "error", title: "Something went wrong", message: (e as Error).message });
    } finally {
      setBusyId(null);
      setConfirmRemove(null);
    }
  };

  const addScannedFriend = async (targetId: number) => {
    setScanning(true);
    try {
      const res = await socialService.addFriendByQr(targetId);
      telegram.hapticNotify("success");
      showToast({
        type: res.message === "Already friends" ? "info" : "success",
        title: res.message,
        message: res.user.display_name,
      });
      await refresh();
      if (res.friendship === "pending_outgoing") setTab("requests");
    } catch (e) {
      telegram.hapticNotify("error");
      const status = (e as { status?: number }).status;
      showToast({
        type: "error",
        title: status === 404 ? "User not found" : "Could not add friend",
        message: status === 404 ? "This QR code doesn't belong to a UniPrism student." : (e as Error).message,
      });
    } finally {
      setScanning(false);
    }
  };

  const startScan = () => {
    let scanned: number | null = null;
    let invalid = false;
    const opened = telegram.scanQr(
      "Scan a friend's UniPrism QR code",
      (data) => {
        const id = telegramIdFromQr(data);
        if (id === null) invalid = true;
        else scanned = id;
        return true;
      },
      () => {
        if (invalid) {
          showToast({ type: "warning", title: "Not a UniPrism code", message: "Ask your friend to open My QR Code." });
        } else if (scanned !== null && scanned === myId) {
          showToast({ type: "info", title: "That's your own code", message: "Share it with a friend instead." });
        } else if (scanned !== null) {
          void addScannedFriend(scanned);
        }
      },
    );
    if (!opened) {
      showToast({
        type: "info",
        title: "Scanner unavailable",
        message: "Open UniPrism inside the Telegram app to scan QR codes.",
      });
    }
  };

  const tabs: { id: Tab; label: string; icon: IconName; badge: number }[] = [
    { id: "friends", label: "Friends", icon: "users", badge: 0 },
    { id: "messages", label: "Messages", icon: "inbox", badge: unreadTotal },
    { id: "requests", label: "Requests", icon: "user-plus", badge: incomingCount },
  ];

  return (
    <div className="space-y-4">
      {/* Hero */}
      <Card variant="glow">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-surface-elevated text-accent">
            <Icon name="users" size={26} strokeWidth={1.75} />
          </div>
          <div className="flex-1">
            <h1 className="text-lg font-bold text-content-primary">My Friends</h1>
            <p className="mt-0.5 text-xs text-content-muted">
              Students you met in Study Together or added by QR. Message them anytime.
            </p>
          </div>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
          <Stat label="Friends" value={friends?.length ?? 0} className="text-content-primary" />
          <Stat label="Unread" value={unreadTotal} className={unreadTotal ? "text-danger" : "text-content-primary"} />
          <Stat label="Requests" value={incomingCount} className={incomingCount ? "text-accent" : "text-content-primary"} />
        </div>
        <div className="mt-3 grid grid-cols-2 gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setQrOpen(true)}
            leftIcon={<Icon name="qr-code" size={16} className="text-gold" />}
          >
            My QR Code
          </Button>
          <Button
            size="sm"
            onClick={startScan}
            isLoading={scanning}
            leftIcon={<Icon name="scan" size={16} strokeWidth={2} />}
          >
            Scan QR
          </Button>
        </div>
      </Card>

      <MyQrModal isOpen={qrOpen} onClose={() => setQrOpen(false)} />

      {/* Tabs */}
      <div role="tablist" className="grid grid-cols-3 gap-1 rounded-2xl border border-border bg-surface-subtle p-1">
        {tabs.map((t) => {
          const active = t.id === tab;
          return (
            <button
              key={t.id}
              role="tab"
              type="button"
              aria-selected={active}
              onClick={() => setTab(t.id)}
              className={`relative flex items-center justify-center gap-1.5 rounded-xl px-2 py-2 text-xs font-semibold transition-colors ${
                active ? "text-accent" : "text-content-muted hover:text-content-primary"
              }`}
            >
              {active && (
                <motion.span
                  layoutId="friends-tab"
                  className="absolute inset-0 rounded-xl bg-surface-elevated shadow-sm"
                  transition={{ type: "spring", stiffness: 400, damping: 32 }}
                />
              )}
              <Icon name={t.icon} size={15} strokeWidth={2} className="relative" />
              <span className="relative">{t.label}</span>
              {t.badge > 0 && (
                <span className="relative flex h-4 min-w-4 items-center justify-center rounded-full bg-danger px-1 text-[10px] font-bold text-white">
                  {t.badge > 99 ? "99+" : t.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {loadError && (
        <Card variant="subtle">
          <div className="flex items-center gap-2 text-xs text-danger">
            <Icon name="warning" size={14} />
            <span className="flex-1">Could not load your friends. Check your connection.</span>
            <button type="button" onClick={refresh} className="font-semibold underline">
              Retry
            </button>
          </div>
        </Card>
      )}

      {loading ? (
        <ListSkeleton />
      ) : tab === "friends" ? (
        /* -------------------- Friends -------------------- */
        friends && friends.length === 0 ? (
          <EmptyCard
            icon="users"
            title="No friends yet"
            text="Meet students in Study Together, or scan a classmate's QR code to add them instantly."
            action={
              <Button onClick={() => navigate(ROUTES.LIVE_CHAT)} leftIcon={<Icon name="video" size={16} />}>
                Study Together
              </Button>
            }
          />
        ) : (
          <>
            {(friends?.length ?? 0) > 3 && (
              <div className="relative">
                <Icon
                  name="search"
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-content-faint"
                />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search friends..."
                  className="input-base pl-9"
                />
              </div>
            )}
            {filteredFriends.length === 0 ? (
              <Card>
                <p className="py-6 text-center text-sm text-content-muted">No friends match "{search}".</p>
              </Card>
            ) : (
              <div className="space-y-2">
                <AnimatePresence initial={false}>
                  {filteredFriends.map((f) => (
                    <motion.div
                      key={f.user.telegram_id}
                      layout
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, x: -20 }}
                    >
                      <Card padding="sm">
                        <div className="flex items-center gap-3">
                          <button
                            type="button"
                            onClick={() => openChat(f.user.telegram_id)}
                            className="flex min-w-0 flex-1 items-center gap-3 text-left"
                          >
                            <div className="relative">
                              <Avatar name={f.user.display_name} photoUrl={f.user.photo_url} />
                              {f.unread_count > 0 && <UnreadDot className="absolute -right-0.5 -top-0.5" />}
                            </div>
                            <div className="min-w-0 flex-1">
                              <p className="truncate text-sm font-semibold text-content-primary">
                                {f.user.display_name}
                              </p>
                              <div className="mt-0.5 flex items-center gap-1.5">
                                <UserRating user={f.user} />
                                {f.unread_count > 0 && (
                                  <span className="text-[10px] font-semibold text-danger">
                                    {f.unread_count} new
                                  </span>
                                )}
                              </div>
                            </div>
                          </button>
                          <div className="flex items-center gap-1">
                            <IconAction
                              icon="chat"
                              label={`Message ${f.user.display_name}`}
                              onClick={() => openChat(f.user.telegram_id)}
                            />
                            <IconAction
                              icon="star"
                              label={`Rate ${f.user.display_name}`}
                              onClick={() =>
                                setRateTarget([{ telegramId: f.user.telegram_id, name: f.user.display_name }])
                              }
                            />
                            {confirmRemove === f.user.telegram_id ? (
                              <Button
                                size="sm"
                                variant="danger"
                                isLoading={busyId === f.user.telegram_id}
                                onClick={() =>
                                  runAction(
                                    f.user.telegram_id,
                                    () => socialService.removeFriend(f.user.telegram_id),
                                    "Friend removed",
                                  )
                                }
                                onBlur={() => setConfirmRemove(null)}
                              >
                                Remove
                              </Button>
                            ) : (
                              <IconAction
                                icon="delete"
                                label={`Remove ${f.user.display_name}`}
                                onClick={() => setConfirmRemove(f.user.telegram_id)}
                                danger
                              />
                            )}
                          </div>
                        </div>
                      </Card>
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            )}
          </>
        )
      ) : tab === "messages" ? (
        /* -------------------- Inbox -------------------- */
        conversations && conversations.length === 0 ? (
          <EmptyCard
            icon="inbox"
            title="No messages yet"
            text='Open a friend and say hello, or tap "Send Message" after a study session.'
          />
        ) : (
          <Card padding="none" className="divide-y divide-border overflow-hidden">
            {conversations?.map((c) => {
              const mine = c.last_message.sender_id !== c.user.telegram_id;
              const unread = c.unread_count > 0;
              return (
                <button
                  key={c.user.telegram_id}
                  type="button"
                  onClick={() => openChat(c.user.telegram_id)}
                  className={`flex w-full items-center gap-3 px-3 py-3 text-left transition-colors hover:bg-surface-subtle ${
                    unread ? "bg-accent-soft/40" : ""
                  }`}
                >
                  <Avatar name={c.user.display_name} photoUrl={c.user.photo_url} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline gap-2">
                      <p
                        className={`truncate text-sm ${unread ? "font-bold text-content-primary" : "font-semibold text-content-primary"}`}
                      >
                        {c.user.display_name}
                      </p>
                      {!c.is_friend && (
                        <span className="shrink-0 rounded-full border border-border px-1.5 text-[9px] font-semibold uppercase tracking-wider text-content-faint">
                          New
                        </span>
                      )}
                      <span className="ml-auto shrink-0 text-[10px] text-content-faint">
                        {formatRelative(c.last_message.timestamp)}
                      </span>
                    </div>
                    <div className="mt-0.5 flex items-center gap-1">
                      {mine && <ReadReceipt read={c.last_message.is_read} />}
                      <p
                        className={`min-w-0 flex-1 truncate text-xs ${unread ? "font-semibold text-content-primary" : "text-content-muted"}`}
                      >
                        {mine && "You: "}
                        {truncate(c.last_message.text, 60)}
                      </p>
                      {unread && (
                        <span
                          className="flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-danger px-1.5 text-[10px] font-bold text-white"
                          aria-label={`${c.unread_count} unread`}
                        >
                          {c.unread_count > 99 ? "99+" : c.unread_count}
                        </span>
                      )}
                    </div>
                  </div>
                </button>
              );
            })}
          </Card>
        )
      ) : (
        /* -------------------- Requests -------------------- */
        <div className="space-y-4">
          <section>
            <SectionTitle title="Incoming" count={requests?.incoming.length ?? 0} />
            {requests?.incoming.length ? (
              <div className="space-y-2">
                {requests.incoming.map((r) => (
                  <Card key={r.user.telegram_id} padding="sm">
                    <div className="flex items-center gap-3">
                      <Avatar name={r.user.display_name} photoUrl={r.user.photo_url} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-content-primary">{r.user.display_name}</p>
                        <p className="text-[10px] text-content-faint">Sent {formatRelative(r.created_at)}</p>
                      </div>
                      <Button
                        size="sm"
                        isLoading={busyId === r.user.telegram_id}
                        onClick={() =>
                          runAction(
                            r.user.telegram_id,
                            () => socialService.acceptFriend(r.user.telegram_id),
                            `You and ${r.user.display_name} are now friends`,
                          )
                        }
                        leftIcon={<Icon name="check" size={14} strokeWidth={2.5} />}
                      >
                        Accept
                      </Button>
                      <IconAction
                        icon="close"
                        label="Decline"
                        danger
                        onClick={() =>
                          runAction(
                            r.user.telegram_id,
                            () => socialService.removeFriend(r.user.telegram_id),
                            "Request declined",
                          )
                        }
                      />
                    </div>
                  </Card>
                ))}
              </div>
            ) : (
              <p className="rounded-2xl border border-dashed border-border px-4 py-5 text-center text-xs text-content-faint">
                No incoming requests.
              </p>
            )}
          </section>

          {requests && requests.outgoing.length > 0 && (
            <section>
              <SectionTitle title="Sent" count={requests.outgoing.length} />
              <div className="space-y-2">
                {requests.outgoing.map((r) => (
                  <Card key={r.user.telegram_id} padding="sm" variant="subtle">
                    <div className="flex items-center gap-3">
                      <Avatar name={r.user.display_name} photoUrl={r.user.photo_url} size="sm" />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-content-primary">{r.user.display_name}</p>
                        <p className="flex items-center gap-1 text-[10px] text-content-faint">
                          <Icon name="clock" size={10} /> Waiting for response
                        </p>
                      </div>
                      <Button
                        size="sm"
                        variant="ghost"
                        isLoading={busyId === r.user.telegram_id}
                        onClick={() =>
                          runAction(
                            r.user.telegram_id,
                            () => socialService.removeFriend(r.user.telegram_id),
                            "Request cancelled",
                          )
                        }
                      >
                        Cancel
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      <PostCallModal
        partners={rateTarget}
        onClose={() => setRateTarget([])}
        title={rateTarget[0] ? `Rate ${rateTarget[0].name}` : undefined}
        onChanged={refresh}
      />
    </div>
  );
}

/* ================================================================== */
/* Chat thread                                                         */
/* ================================================================== */

interface UiMessage extends DirectMessage {
  /** Optimistic message not yet confirmed by the server. */
  pending?: boolean;
  failed?: boolean;
}

function mergeMessages(prev: UiMessage[], incoming: DirectMessage[]): UiMessage[] {
  const byId = new Map<number, UiMessage>();
  for (const m of prev) byId.set(m.id, m);
  for (const m of incoming) byId.set(m.id, m); // server copy wins (fresh is_read)
  const confirmed = [...byId.values()].filter((m) => m.id > 0).sort((a, b) => a.id - b.id);
  const optimistic = prev.filter((m) => m.id < 0);
  return [...confirmed, ...optimistic];
}

function dayLabel(iso: string): string {
  const d = new Date(iso);
  const today = new Date();
  const yesterday = new Date();
  yesterday.setDate(today.getDate() - 1);
  if (d.toDateString() === today.toDateString()) return "Today";
  if (d.toDateString() === yesterday.toDateString()) return "Yesterday";
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: d.getFullYear() === today.getFullYear() ? undefined : "numeric" });
}

function timeLabel(iso: string): string {
  return new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

function ChatThread({ userId, onBack }: { userId: number; onBack: () => void }) {
  const showToast = useToastStore((s) => s.show);
  const [profile, setProfile] = useState<SocialProfile | null>(null);
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [hasMore, setHasMore] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [friendBusy, setFriendBusy] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const stickToBottom = useRef(true);
  const markingRef = useRef(false);
  const tempId = useRef(-1);
  const initialLoad = useRef(true);

  const fetchLatest = useCallback(async () => {
    try {
      const t = await socialService.getThread(userId);
      setProfile(t.user);
      setMessages((prev) => mergeMessages(prev, t.messages));
      if (initialLoad.current) {
        setHasMore(t.has_more);
        initialLoad.current = false;
      }
      setError(null);
    } catch (e) {
      if (initialLoad.current) setError((e as Error).message || "Could not load this conversation.");
    }
  }, [userId]);

  usePolling(fetchLatest, THREAD_POLL_MS);

  // Read receipts: as soon as unread messages from them are on screen, mark them read.
  const hasUnreadIncoming = messages.some((m) => m.sender_id === userId && !m.is_read);
  useEffect(() => {
    if (!hasUnreadIncoming || markingRef.current || document.visibilityState !== "visible") return;
    markingRef.current = true;
    socialService
      .markRead(userId)
      .then(() =>
        setMessages((prev) =>
          prev.map((m) => (m.sender_id === userId && !m.is_read ? { ...m, is_read: true, read_at: new Date().toISOString() } : m)),
        ),
      )
      .catch(() => {})
      .finally(() => {
        markingRef.current = false;
      });
  }, [hasUnreadIncoming, userId]);

  // Keep the view pinned to the newest message unless the user scrolled up.
  useLayoutEffect(() => {
    const el = scrollRef.current;
    if (el && stickToBottom.current) el.scrollTop = el.scrollHeight;
  }, [messages.length]);

  const onScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  };

  const loadOlder = async () => {
    const oldest = messages.find((m) => m.id > 0);
    if (!oldest) return;
    const el = scrollRef.current;
    const prevHeight = el?.scrollHeight ?? 0;
    setLoadingOlder(true);
    try {
      const t = await socialService.getThread(userId, { beforeId: oldest.id });
      stickToBottom.current = false;
      setMessages((prev) => mergeMessages(prev, t.messages));
      setHasMore(t.has_more);
      // Preserve scroll position after prepending.
      requestAnimationFrame(() => {
        if (el) el.scrollTop = el.scrollHeight - prevHeight;
      });
    } catch {
      showToast({ type: "error", title: "Could not load earlier messages" });
    } finally {
      setLoadingOlder(false);
    }
  };

  const send = async (text: string, retryId?: number) => {
    const trimmed = text.trim().slice(0, 2000);
    if (!trimmed) return;
    const id = retryId ?? tempId.current--;
    const optimistic: UiMessage = {
      id,
      sender_id: 0,
      receiver_id: userId,
      text: trimmed,
      is_read: false,
      read_at: null,
      timestamp: new Date().toISOString(),
      pending: true,
    };
    stickToBottom.current = true;
    setMessages((prev) =>
      retryId ? prev.map((m) => (m.id === retryId ? optimistic : m)) : [...prev, optimistic],
    );
    try {
      const saved = await socialService.sendMessage(userId, trimmed);
      setMessages((prev) => mergeMessages(prev.filter((m) => m.id !== id), [saved]));
    } catch (e) {
      setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, pending: false, failed: true } : m)));
      showToast({ type: "error", title: "Message not sent", message: (e as Error).message });
    }
  };

  const submit = () => {
    if (!input.trim()) return;
    void send(input);
    setInput("");
    inputRef.current?.focus();
  };

  const addFriend = async () => {
    if (!profile) return;
    setFriendBusy(true);
    try {
      const res =
        profile.friendship === "pending_incoming"
          ? await socialService.acceptFriend(userId)
          : await socialService.addFriend(userId);
      setProfile({ ...profile, friendship: res.friendship });
      showToast({ type: "success", title: res.friendship === "friends" ? "You're now friends" : "Friend request sent" });
    } catch (e) {
      showToast({ type: "error", title: "Could not add friend", message: (e as Error).message });
    } finally {
      setFriendBusy(false);
    }
  };

  const isMine = (m: UiMessage) => m.sender_id !== userId;
  const lastMineId = [...messages].reverse().find((m) => isMine(m) && !m.pending && !m.failed)?.id;
  const name = profile?.display_name ?? "Conversation";

  return (
    <div
      className="-mx-4 -mt-4 flex flex-col"
      style={{ height: "calc(100dvh - 9rem - env(safe-area-inset-top))" }}
    >
      {/* Thread header */}
      <div className="flex items-center gap-3 border-b border-border bg-surface-elevated px-4 py-2.5">
        <button
          type="button"
          onClick={onBack}
          aria-label="Back to messages"
          className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface-primary text-content-primary transition-colors hover:bg-surface-subtle active:scale-95"
        >
          <Icon name="chevron-left" size={20} strokeWidth={2.25} />
        </button>
        <Avatar name={name} photoUrl={profile?.photo_url} size="sm" />
        <div className="min-w-0 flex-1">
          {profile ? (
            <>
              <p className="truncate text-sm font-bold text-content-primary">{name}</p>
              <UserRating user={profile} />
            </>
          ) : (
            <Skeleton className="h-4 w-28" />
          )}
        </div>
        {profile && profile.friendship !== "friends" && (
          <Button
            size="sm"
            variant="secondary"
            isLoading={friendBusy}
            disabled={profile.friendship === "pending_outgoing"}
            onClick={addFriend}
            leftIcon={
              <Icon
                name={profile.friendship === "pending_outgoing" ? "clock" : "user-plus"}
                size={14}
                className="text-accent"
              />
            }
          >
            {profile.friendship === "pending_outgoing"
              ? "Requested"
              : profile.friendship === "pending_incoming"
                ? "Accept"
                : "Add"}
          </Button>
        )}
      </div>

      {/* Messages */}
      <div ref={scrollRef} onScroll={onScroll} className="flex-1 overflow-y-auto bg-surface-primary px-4 py-3">
        {error ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
            <Icon name="error" size={32} className="text-danger" />
            <p className="max-w-xs text-sm text-content-muted">{error}</p>
            <Button size="sm" variant="secondary" onClick={fetchLatest}>
              Try again
            </Button>
          </div>
        ) : !profile ? (
          <div className="space-y-3 pt-2">
            <Skeleton className="h-10 w-2/3 rounded-2xl" />
            <Skeleton className="ml-auto h-10 w-1/2 rounded-2xl" />
            <Skeleton className="h-10 w-3/5 rounded-2xl" />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <Avatar name={name} photoUrl={profile?.photo_url} size="lg" />
            <p className="mt-3 text-sm font-semibold text-content-primary">Start a conversation with {name}</p>
            <p className="mt-1 max-w-xs text-xs text-content-muted">
              Messages are private between the two of you.
            </p>
          </div>
        ) : (
          <>
            {hasMore && (
              <div className="mb-3 flex justify-center">
                <Button size="sm" variant="ghost" isLoading={loadingOlder} onClick={loadOlder}>
                  Load earlier messages
                </Button>
              </div>
            )}
            {messages.map((m, i) => {
              const mine = isMine(m);
              const prev = messages[i - 1];
              const newDay = !prev || new Date(prev.timestamp).toDateString() !== new Date(m.timestamp).toDateString();
              const grouped = !newDay && prev && isMine(prev) === mine;
              return (
                <div key={m.id}>
                  {newDay && (
                    <div className="my-3 flex justify-center">
                      <span className="rounded-full bg-surface-subtle px-2.5 py-0.5 text-[10px] font-semibold text-content-faint">
                        {dayLabel(m.timestamp)}
                      </span>
                    </div>
                  )}
                  <motion.div
                    initial={m.pending ? { opacity: 0, y: 6 } : false}
                    animate={{ opacity: 1, y: 0 }}
                    className={`flex ${mine ? "justify-end" : "justify-start"} ${grouped ? "mt-0.5" : "mt-2"}`}
                  >
                    <div
                      className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm shadow-sm ${
                        mine
                          ? `bg-accent-gradient text-white ${grouped ? "rounded-tr-md" : "rounded-br-md"}`
                          : `border border-border bg-surface-elevated text-content-primary ${grouped ? "rounded-tl-md" : "rounded-bl-md"}`
                      } ${m.failed ? "opacity-60" : ""}`}
                    >
                      <p className="whitespace-pre-wrap break-words">{m.text}</p>
                      <div
                        className={`mt-0.5 flex items-center justify-end gap-1 text-[10px] ${mine ? "text-white/75" : "text-content-faint"}`}
                      >
                        <span>{timeLabel(m.timestamp)}</span>
                        {mine &&
                          (m.pending ? (
                            <Icon name="clock" size={11} aria-label="Sending" />
                          ) : m.failed ? null : (
                            <ReadReceipt read={m.is_read} onAccent />
                          ))}
                      </div>
                    </div>
                  </motion.div>
                  {m.failed && (
                    <div className="mt-1 flex justify-end">
                      <button
                        type="button"
                        onClick={() => send(m.text, m.id)}
                        className="flex items-center gap-1 text-[10px] font-semibold text-danger"
                      >
                        <Icon name="warning" size={11} /> Not sent. Tap to retry
                      </button>
                    </div>
                  )}
                  {m.id === lastMineId && (
                    <p className="mt-0.5 text-right text-[10px] text-content-faint">
                      {m.is_read && m.read_at ? `Seen ${formatRelative(m.read_at)}` : "Delivered"}
                    </p>
                  )}
                </div>
              );
            })}
          </>
        )}
      </div>

      {/* Composer */}
      <div className="flex items-end gap-2 border-t border-border bg-surface-elevated px-3 py-2">
        <textarea
          ref={inputRef}
          value={input}
          rows={1}
          maxLength={2000}
          disabled={!profile}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder={profile ? `Message ${name}...` : "Loading..."}
          className="max-h-28 min-h-[40px] flex-1 resize-none rounded-2xl border border-border bg-surface-subtle px-3.5 py-2.5 text-sm text-content-primary placeholder:text-content-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
        />
        <Button
          onClick={submit}
          disabled={!input.trim() || !profile}
          aria-label="Send message"
          className="h-10 w-10 shrink-0 rounded-full !p-0"
        >
          <Icon name="send" size={17} strokeWidth={2} />
        </Button>
      </div>
    </div>
  );
}

/* ================================================================== */
/* Small pieces                                                        */
/* ================================================================== */

/** Sent = single check, Read = double check (gold on light surfaces). */
function ReadReceipt({ read, onAccent = false }: { read: boolean; onAccent?: boolean }) {
  return (
    <Icon
      name={read ? "check-double" : "check"}
      size={13}
      strokeWidth={2.25}
      aria-hidden={false}
      aria-label={read ? "Read" : "Sent"}
      role="img"
      className={
        onAccent
          ? read
            ? "text-white"
            : "text-white/60"
          : read
            ? "shrink-0 text-gold"
            : "shrink-0 text-content-faint"
      }
    />
  );
}

function UnreadDot({ className = "" }: { className?: string }) {
  return (
    <span className={`flex h-3 w-3 ${className || "relative"}`} role="status" aria-label="Unread messages">
      <span className="absolute inline-flex h-3 w-3 animate-ping rounded-full bg-danger/60" />
      <span className="relative inline-flex h-3 w-3 rounded-full border-2 border-surface-elevated bg-danger" />
    </span>
  );
}

function UserRating({ user }: { user: UserCard }) {
  return user.rating_count > 0 ? (
    <RatingBadge average={user.rating_average} count={user.rating_count} size="sm" />
  ) : (
    <span className="text-[10px] text-content-faint">No ratings yet</span>
  );
}

function Stat({ label, value, className }: { label: string; value: number; className: string }) {
  return (
    <div className="rounded-xl bg-surface-elevated/70 px-3 py-2">
      <p className="text-content-faint">{label}</p>
      <p className={`text-base font-bold ${className}`}>{value}</p>
    </div>
  );
}

function IconAction({
  icon,
  label,
  onClick,
  danger = false,
}: {
  icon: IconName;
  label: string;
  onClick: () => void;
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      className={`flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface-elevated transition-colors active:scale-95 ${
        danger
          ? "text-content-faint hover:border-danger/40 hover:text-danger"
          : "text-content-primary hover:border-accent/40 hover:text-accent"
      }`}
    >
      <Icon name={icon} size={16} strokeWidth={1.75} />
    </button>
  );
}

function SectionTitle({ title, count }: { title: string; count: number }) {
  return (
    <h2 className="mb-2 flex items-center gap-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">
      {title}
      <span className="rounded-full bg-surface-subtle px-1.5 text-[10px]">{count}</span>
    </h2>
  );
}

function EmptyCard({
  icon,
  title,
  text,
  action,
}: {
  icon: IconName;
  title: string;
  text: string;
  action?: ReactNode;
}) {
  return (
    <Card>
      <div className="flex flex-col items-center py-8 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-soft text-accent">
          <Icon name={icon} size={28} strokeWidth={1.5} />
        </div>
        <p className="mt-3 text-sm font-semibold text-content-primary">{title}</p>
        <p className="mt-1 max-w-xs text-xs text-content-muted">{text}</p>
        {action && <div className="mt-4">{action}</div>}
      </div>
    </Card>
  );
}

function ListSkeleton() {
  return (
    <div className="space-y-2">
      {[0, 1, 2].map((i) => (
        <Card key={i} padding="sm">
          <div className="flex items-center gap-3">
            <Skeleton variant="circle" className="h-12 w-12" />
            <div className="flex-1 space-y-1.5">
              <Skeleton className="w-32" />
              <Skeleton className="w-20 opacity-60" />
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
