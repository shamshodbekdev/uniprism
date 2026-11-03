import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Skeleton, ListSkeleton } from "@/components/ui/Skeleton";
import { NumberCounter } from "@/components/ui/NumberCounter";
import { Icon, type IconName } from "@/components/icons";
import { Avatar } from "@/components/social/PostCallModal";
import { usePolling } from "@/hooks/usePolling";
import { telegram } from "@/lib/telegram";
import { copyToClipboard, referralService } from "@/services/referralService";
import { useToastStore } from "@/store/toastStore";
import { useUserStore } from "@/store/userStore";
import type { ReferralStats, ReferredFriend } from "@/types/referral";

const POLL_MS = 20_000;
// Fixed brand gradient (warm dark → terracotta) — reads premium in both themes.
const HERO_GRADIENT = "linear-gradient(140deg, #1A1A1A 0%, #2A1C16 55%, #6B2F1C 100%)";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function Referral() {
  const showToast = useToastStore((s) => s.show);
  const user = useUserStore((s) => s.user);
  const setUser = useUserStore((s) => s.setUser);

  const [stats, setStats] = useState<ReferralStats | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [copied, setCopied] = useState<"link" | "code" | null>(null);
  const copiedTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await referralService.getStats();
      setStats(data);
      setLoadError(false);
    } catch {
      setLoadError(true);
    }
  }, []);

  usePolling(load, POLL_MS);

  // Keep the global balance (header, wallet) in sync with referral payouts.
  useEffect(() => {
    if (stats && user && user.coin_balance !== stats.coin_balance) {
      setUser({ ...user, coin_balance: stats.coin_balance });
    }
  }, [stats, user, setUser]);

  useEffect(() => () => {
    if (copiedTimer.current) clearTimeout(copiedTimer.current);
  }, []);

  const copy = async (what: "link" | "code") => {
    if (!stats) return;
    const ok = await copyToClipboard(what === "link" ? stats.referral_link : stats.referral_code);
    if (!ok) {
      showToast({ type: "error", title: "Couldn't copy", message: "Long-press the link to copy it manually." });
      return;
    }
    telegram.hapticNotify("success");
    setCopied(what);
    if (copiedTimer.current) clearTimeout(copiedTimer.current);
    copiedTimer.current = setTimeout(() => setCopied(null), 2000);
    showToast({ type: "success", title: what === "link" ? "Invite link copied" : "Referral code copied" });
  };

  const share = () => {
    if (!stats) return;
    telegram.haptic("medium");
    telegram.openTelegramLink(referralService.shareUrl(stats.referral_link, stats.share_text));
  };

  if (!stats && !loadError) return <ReferralSkeleton />;

  if (!stats) {
    return (
      <Card variant="subtle" className="mt-2">
        <div className="flex flex-col items-center gap-3 py-8 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-danger-soft text-danger">
            <Icon name="warning" size={24} />
          </div>
          <div>
            <p className="text-sm font-semibold text-content-primary">Couldn't load your referrals</p>
            <p className="mt-1 text-xs text-content-muted">Check your connection and try again.</p>
          </div>
          <Button size="sm" variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4 pb-2">
      <HeroCard stats={stats} />

      <HowItWorks reward={stats.coins_per_referral} channel={stats.channel_username} />

      {/* ===== Invite link ===== */}
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="link" size={16} className="text-accent" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-content-primary">Your invite link</h2>
          </div>

          <button
            type="button"
            onClick={() => copy("link")}
            className="mt-3 flex w-full items-center gap-3 rounded-xl border border-dashed border-accent/40 bg-accent-soft/60 px-3 py-3 text-left transition-colors active:bg-accent-soft"
            aria-label="Copy invite link"
          >
            <span className="min-w-0 flex-1 truncate font-mono text-xs text-content-primary">
              {stats.referral_link.replace(/^https:\/\//, "")}
            </span>
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-surface-elevated text-accent shadow-sm">
              <Icon name={copied === "link" ? "check" : "copy"} size={14} strokeWidth={2} />
            </span>
          </button>

          <div className="mt-2 flex items-center justify-between gap-2 text-xs">
            <span className="text-content-muted">Referral code</span>
            <button
              type="button"
              onClick={() => copy("code")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-surface-subtle px-2 py-1 font-mono font-semibold text-content-primary transition-colors active:bg-border"
              aria-label="Copy referral code"
            >
              {stats.referral_code}
              <Icon
                name={copied === "code" ? "check" : "copy"}
                size={12}
                strokeWidth={2}
                className={copied === "code" ? "text-success" : "text-content-faint"}
              />
            </button>
          </div>

          <div className="mt-4 space-y-2">
            <Button fullWidth onClick={share} leftIcon={<Icon name="send" size={16} strokeWidth={2} />}>
              Share via Telegram
            </Button>
            <Button
              fullWidth
              variant="secondary"
              onClick={() => copy("link")}
              leftIcon={
                <Icon
                  name={copied === "link" ? "check" : "copy"}
                  size={16}
                  strokeWidth={2}
                  className={copied === "link" ? "text-success" : undefined}
                />
              }
            >
              {copied === "link" ? "Copied!" : "Copy Link"}
            </Button>
          </div>
        </Card>
      </motion.div>

      {/* ===== My referrals ===== */}
      <section aria-labelledby="my-referrals" className="space-y-2">
        <div className="flex items-end justify-between px-1">
          <div className="flex items-center gap-2">
            <Icon name="users" size={16} className="text-accent" />
            <h2 id="my-referrals" className="text-sm font-bold uppercase tracking-wider text-content-primary">
              My Referrals
            </h2>
          </div>
          {stats.invited_count > 0 && (
            <span className="text-xs text-content-muted">
              {stats.completed_count} joined
              {stats.pending_count > 0 && ` · ${stats.pending_count} pending`}
            </span>
          )}
        </div>

        {loadError && (
          <div className="flex items-center gap-2 rounded-xl bg-danger-soft px-3 py-2 text-xs text-danger">
            <Icon name="warning" size={14} />
            <span className="flex-1">Showing saved data — couldn't refresh.</span>
            <button type="button" onClick={load} className="font-semibold underline">
              Retry
            </button>
          </div>
        )}

        {stats.referrals.length === 0 ? (
          <EmptyReferrals reward={stats.coins_per_referral} onShare={share} />
        ) : (
          <div className="space-y-2">
            <AnimatePresence initial={false}>
              {stats.referrals.map((friend, i) => (
                <motion.div
                  key={friend.telegram_id}
                  layout
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: Math.min(i, 8) * 0.03 }}
                >
                  <ReferralRow friend={friend} channel={stats.channel_username} />
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </section>
    </div>
  );
}

/* ================================================================== */
/* Hero                                                                */
/* ================================================================== */

function HeroCard({ stats }: { stats: ReferralStats }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="relative overflow-hidden rounded-3xl border border-white/5 p-5 text-[#FAF7F2] shadow-accent-lg"
      style={{ background: HERO_GRADIENT }}
    >
      <HeroDecoration />

      <div className="relative">
        <div className="flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-widest text-[#FAF7F2]/80">
            <Icon name="gift" size={12} strokeWidth={2} />
            Invite &amp; Earn
          </span>
          <span className="rounded-full bg-[#E8A33D]/15 px-2.5 py-1 text-[11px] font-bold text-[#E8A33D]">
            +{stats.coins_per_referral} per friend
          </span>
        </div>

        <p className="mt-5 text-xs font-medium uppercase tracking-wider text-[#FAF7F2]/60">Your balance</p>
        <div className="mt-1 flex items-baseline gap-2">
          <span className="flex h-8 w-8 items-center justify-center self-center rounded-full bg-[#E8A33D] text-[#1A1A1A] shadow-[0_0_24px_rgba(232,163,61,0.45)]">
            <Icon name="coin" size={18} strokeWidth={2} />
          </span>
          <NumberCounter value={stats.coin_balance} className="text-4xl font-extrabold tracking-tight" />
          <span className="text-sm font-medium text-[#FAF7F2]/60">coins</span>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-2">
          <HeroStat icon="users" label="Friends invited" value={stats.invited_count} />
          <HeroStat icon="sparkles" label="Coins earned" value={stats.total_earned} prefix="+" gold />
        </div>
      </div>
    </motion.div>
  );
}

function HeroStat({
  icon,
  label,
  value,
  prefix = "",
  gold = false,
}: {
  icon: IconName;
  label: string;
  value: number;
  prefix?: string;
  gold?: boolean;
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.06] px-3 py-2.5 backdrop-blur-sm">
      <div className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-[#FAF7F2]/55">
        <Icon name={icon} size={12} strokeWidth={2} />
        {label}
      </div>
      <NumberCounter
        value={value}
        prefix={value > 0 ? prefix : ""}
        className={`mt-1 block text-2xl font-bold ${gold ? "text-[#E8A33D]" : "text-[#FAF7F2]"}`}
      />
    </div>
  );
}

function HeroDecoration() {
  return (
    <svg
      className="pointer-events-none absolute -right-10 -top-10 h-52 w-52"
      viewBox="0 0 200 200"
      fill="none"
      aria-hidden
    >
      <circle cx="100" cy="100" r="96" stroke="#C65D3B" strokeOpacity="0.35" strokeWidth="1.5" />
      <circle cx="100" cy="100" r="70" stroke="#E8A33D" strokeOpacity="0.25" strokeWidth="1.5" strokeDasharray="4 6" />
      <circle cx="100" cy="100" r="44" fill="#C65D3B" fillOpacity="0.18" />
      <path
        d="M150 36l3.2 8.8L162 48l-8.8 3.2L150 60l-3.2-8.8L138 48l8.8-3.2L150 36z"
        fill="#E8A33D"
        fillOpacity="0.8"
      />
      <circle cx="48" cy="150" r="3" fill="#E8A33D" fillOpacity="0.6" />
      <circle cx="170" cy="120" r="2" fill="#FAF7F2" fillOpacity="0.5" />
    </svg>
  );
}

/* ================================================================== */
/* How it works                                                        */
/* ================================================================== */

function HowItWorks({ reward, channel }: { reward: number; channel: string }) {
  const steps: { icon: IconName; title: string; text: string }[] = [
    { icon: "send", title: "Share", text: "Send your link to friends" },
    { icon: "user-check", title: "They join", text: `Friend joins ${channel}` },
    { icon: "coin", title: "You earn", text: `+${reward} coins each` },
  ];
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }}>
      <Card padding="sm">
        <ol className="grid grid-cols-3 gap-1">
          {steps.map((s, i) => (
            <li key={s.title} className="relative flex flex-col items-center px-1 text-center">
              {i < steps.length - 1 && (
                <span
                  className="absolute left-[calc(50%+22px)] right-[calc(-50%+22px)] top-5 border-t border-dashed border-border-strong"
                  aria-hidden
                />
              )}
              <span
                className={`relative flex h-10 w-10 items-center justify-center rounded-xl ${
                  i === 2 ? "bg-gold-soft text-gold" : "bg-accent-soft text-accent"
                }`}
              >
                <Icon name={s.icon} size={18} strokeWidth={2} />
              </span>
              <span className="mt-2 text-xs font-bold text-content-primary">{s.title}</span>
              <span className="mt-0.5 text-[10px] leading-tight text-content-muted">{s.text}</span>
            </li>
          ))}
        </ol>
      </Card>
    </motion.div>
  );
}

/* ================================================================== */
/* Referral row                                                        */
/* ================================================================== */

function ReferralRow({ friend, channel }: { friend: ReferredFriend; channel: string }) {
  const done = friend.status === "completed";
  return (
    <Card padding="sm">
      <div className="flex items-center gap-3">
        <Avatar name={friend.display_name} photoUrl={friend.photo_url} />
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-content-primary">{friend.display_name}</p>
          <p className="mt-0.5 flex items-center gap-1 truncate text-xs text-content-muted">
            <Icon name="calendar" size={12} className="shrink-0" />
            {done && friend.completed_at
              ? `Joined ${formatDate(friend.completed_at)}`
              : `Invited ${formatDate(friend.invited_at)}`}
          </p>
          {!done && (
            <p className="mt-0.5 truncate text-[11px] text-content-faint">Waiting to join {channel}</p>
          )}
        </div>
        {done ? (
          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-gold-soft px-2.5 py-1 text-xs font-bold text-gold">
            <Icon name="coin" size={12} strokeWidth={2.25} />+{friend.reward_amount}
          </span>
        ) : (
          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-warning-soft px-2.5 py-1 text-xs font-semibold text-warning">
            <Icon name="clock" size={12} strokeWidth={2.25} />
            Pending
          </span>
        )}
      </div>
    </Card>
  );
}

/* ================================================================== */
/* Empty state                                                         */
/* ================================================================== */

function EmptyReferrals({ reward, onShare }: { reward: number; onShare: () => void }) {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
      <Card className="overflow-hidden">
        <div className="flex flex-col items-center px-2 py-6 text-center">
          <InviteIllustration />
          <h3 className="mt-4 text-base font-bold text-content-primary">Invite your friends and earn coins!</h3>
          <p className="mt-1 max-w-[260px] text-sm text-content-muted">
            You'll get <span className="font-semibold text-gold">+{reward} coins</span> for every friend who joins
            UniPrism with your link.
          </p>
          <Button className="mt-5" onClick={onShare} leftIcon={<Icon name="send" size={16} strokeWidth={2} />}>
            Share via Telegram
          </Button>
        </div>
      </Card>
    </motion.div>
  );
}

function InviteIllustration() {
  return (
    <svg width="168" height="120" viewBox="0 0 168 120" fill="none" aria-hidden className="text-accent">
      {/* backdrop */}
      <ellipse cx="84" cy="108" rx="60" ry="6" className="fill-border" />
      <circle cx="84" cy="56" r="48" className="fill-accent-soft" />

      {/* envelope */}
      <g transform="translate(52 36)">
        <rect x="0" y="10" width="64" height="44" rx="8" className="fill-surface-elevated stroke-accent" strokeWidth="2" />
        <path d="M2 14l30 22 30-22" className="stroke-accent" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        {/* letter peeking out */}
        <rect x="12" y="0" width="40" height="26" rx="4" className="fill-surface-elevated stroke-accent" strokeWidth="2" />
        <path d="M20 9h24M20 16h16" className="stroke-accent" strokeOpacity="0.5" strokeWidth="2" strokeLinecap="round" />
      </g>

      {/* coins */}
      <g>
        <circle cx="128" cy="30" r="11" className="fill-gold" />
        <circle cx="128" cy="30" r="7" className="stroke-surface-elevated" strokeOpacity="0.7" strokeWidth="1.5" />
        <circle cx="142" cy="52" r="7" className="fill-gold" fillOpacity="0.75" />
        <circle cx="30" cy="40" r="8" className="fill-gold" fillOpacity="0.85" />
      </g>

      {/* friend heads */}
      <g>
        <circle cx="26" cy="78" r="9" className="fill-accent" />
        <path d="M12 102c0-8 6-13 14-13s14 5 14 13" className="fill-accent" />
        <circle cx="142" cy="80" r="9" className="fill-accent" fillOpacity="0.7" />
        <path d="M128 104c0-8 6-13 14-13s14 5 14 13" className="fill-accent" fillOpacity="0.7" />
      </g>

      {/* sparkles */}
      <path d="M44 14l2 5 5 2-5 2-2 5-2-5-5-2 5-2 2-5z" className="fill-gold" />
      <path d="M112 8l1.4 3.6L117 13l-3.6 1.4L112 18l-1.4-3.6L107 13l3.6-1.4L112 8z" className="fill-accent" fillOpacity="0.6" />
    </svg>
  );
}

/* ================================================================== */
/* Skeleton                                                            */
/* ================================================================== */

function ReferralSkeleton() {
  return (
    <div className="space-y-4">
      <div className="rounded-3xl p-5" style={{ background: HERO_GRADIENT }}>
        <Skeleton className="h-5 w-28 bg-white/10" />
        <Skeleton className="mt-6 h-3 w-20 bg-white/10" />
        <Skeleton className="mt-2 h-9 w-36 bg-white/10" />
        <div className="mt-5 grid grid-cols-2 gap-2">
          <Skeleton className="h-16 rounded-2xl bg-white/10" />
          <Skeleton className="h-16 rounded-2xl bg-white/10" />
        </div>
      </div>
      <Skeleton variant="card" />
      <Skeleton variant="card" className="h-40" />
      <ListSkeleton count={2} />
    </div>
  );
}
