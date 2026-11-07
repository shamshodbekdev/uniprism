import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon, type IconName } from "@/components/icons";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { MyQrModal } from "@/components/social/MyQrModal";
import { useImageFallback } from "@/hooks/useImageFallback";
import { useUserStore } from "@/store/userStore";
import { ROUTES } from "@/lib/constants";
import { formatCoins } from "@/lib/format";
import { getMe } from "@/services/auth";
import { socialService } from "@/services/social";
import type { UnreadSummary } from "@/types/social";

interface StatItem {
  icon: IconName;
  label: string;
  value: number;
  color: string;
}

interface QuickLink {
  icon: IconName;
  label: string;
  to: string;
  hint: string;
}

export default function Profile() {
  const user = useUserStore((s) => s.user);
  const setUser = useUserStore((s) => s.setUser);
  const navigate = useNavigate();
  const [unread, setUnread] = useState<UnreadSummary | null>(null);
  const [qrOpen, setQrOpen] = useState(false);

  // Refresh profile (rating changes after other users rate us) + social badges.
  useEffect(() => {
    getMe().then(setUser).catch(() => {});
    socialService.getUnread().then(setUnread).catch(() => {});
  }, [setUser]);

  const friendsHint = (() => {
    const parts: string[] = [];
    if (unread?.messages) parts.push(`${unread.messages} unread message${unread.messages === 1 ? "" : "s"}`);
    if (unread?.friend_requests)
      parts.push(`${unread.friend_requests} friend request${unread.friend_requests === 1 ? "" : "s"}`);
    return parts.length ? parts.join(" · ") : "Friends & messages";
  })();

  const stats: StatItem[] = [
    { icon: "essay", label: "Essays", value: 0, color: "text-accent" },
    { icon: "match", label: "Matches", value: 0, color: "text-success" },
    { icon: "activity", label: "Activities", value: 0, color: "text-gold" },
    {
      icon: "scholarship",
      label: "Scholarships",
      value: 0,
      color: "text-content-primary",
    },
  ];

  const quickLinks: QuickLink[] = [
    {
      icon: "wallet",
      label: "Wallet",
      to: ROUTES.WALLET,
      hint: formatCoins(user?.coin_balance ?? 0),
    },
    {
      icon: "shop",
      label: "Shop",
      to: ROUTES.SHOP,
      hint: "Buy coins",
    },
    {
      icon: "friend",
      label: "My Friends",
      to: ROUTES.FRIENDS,
      hint: friendsHint,
    },
    {
      icon: "gift",
      label: "Invite Friends",
      to: ROUTES.REFERRAL,
      hint: "+25 per friend",
    },
  ];

  return (
    <div className="space-y-4">
      {/* ===== HERO ===== */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <Card>
          <div className="flex items-center gap-4">
            <ProfilePhoto url={user?.photo_url} />
            <div className="flex-1">
              <h1 className="text-xl font-bold text-content-primary">
                {user?.full_name ?? "Student"}
              </h1>
              <p className="text-sm text-content-muted">
                @{user?.username ?? "anonymous"}
              </p>
              <div className="mt-1 flex items-center gap-2">
                {user && user.rating_count > 0 ? (
                  <RatingBadge average={user.rating_average} count={user.rating_count} size="sm" />
                ) : (
                  <span className="text-[10px] text-content-faint">No ratings yet</span>
                )}
                <p className="font-mono text-xs text-content-faint">
                  ID: {user?.telegram_id ?? "—"}
                </p>
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setQrOpen(true)}
            className="mt-4 flex w-full items-center gap-3 rounded-xl bg-accent-gradient p-3 text-left text-white shadow-accent transition-transform active:scale-[0.99]"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/15">
              <Icon name="qr-code" size={20} strokeWidth={1.75} />
            </span>
            <span className="flex-1">
              <span className="block text-sm font-semibold">My QR Code</span>
              <span className="block text-xs text-white/80">Let friends scan it to add you</span>
            </span>
            <Icon name="chevron-right" size={18} strokeWidth={2} className="text-white/80" />
          </button>

          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="rounded-xl border border-border bg-surface-subtle p-3 text-center">
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Streak
              </p>
              <p className="mt-1 flex items-center justify-center gap-1.5 text-xl font-bold text-content-primary">
                <Icon
                  name="flame"
                  size={18}
                  strokeWidth={1.75}
                  className="text-danger"
                />
                <span>{user?.streak_count ?? 0}</span>
              </p>
            </div>
            <div className="rounded-xl border border-border bg-surface-subtle p-3 text-center">
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Coins
              </p>
              <p className="mt-1 flex items-center justify-center gap-1.5 text-xl font-bold text-gold">
                <Icon name="coin" size={18} strokeWidth={1.75} />
                <span>{user?.coin_balance ?? 0}</span>
              </p>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* ===== STATS ===== */}
      <Card>
        <h2 className="text-sm font-semibold text-content-primary">
          My Progress
        </h2>
        <div className="mt-3 grid grid-cols-2 gap-3">
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05, duration: 0.2 }}
              className="flex items-center gap-3 rounded-xl border border-border bg-surface-subtle p-3"
            >
              <Icon
                name={stat.icon}
                size={26}
                strokeWidth={1.75}
                className={stat.color}
              />
              <div>
                <p className={`text-lg font-bold ${stat.color}`}>
                  {stat.value}
                </p>
                <p className="text-xs text-content-faint">{stat.label}</p>
              </div>
            </motion.div>
          ))}
        </div>
      </Card>

      {/* ===== QUICK ACCESS ===== */}
      <Card>
        <h2 className="text-sm font-semibold text-content-primary">
          Quick Access
        </h2>
        <div className="mt-3 space-y-2">
          {quickLinks.map((link, i) => (
            <motion.button
              key={link.to}
              type="button"
              onClick={() => navigate(link.to)}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.04, duration: 0.2 }}
              className="flex w-full items-center gap-3 rounded-xl border border-border bg-surface-subtle p-3 text-left transition-colors hover:border-accent/40 hover:bg-surface-elevated active:scale-[0.99]"
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-surface-elevated text-content-primary">
                <Icon name={link.icon} size={20} strokeWidth={1.75} />
              </span>
              <div className="flex-1">
                <p className="text-sm font-semibold text-content-primary">
                  {link.label}
                </p>
                <p className="text-xs text-content-faint">{link.hint}</p>
              </div>
              <Icon
                name="chevron-right"
                size={18}
                strokeWidth={2}
                className="text-content-faint"
              />
            </motion.button>
          ))}
        </div>
      </Card>

      <MyQrModal isOpen={qrOpen} onClose={() => setQrOpen(false)} />
    </div>
  );
}
/** Telegram profile picture, falling back to the default user icon. */
function ProfilePhoto({ url }: { url: string | null | undefined }) {
  const photo = useImageFallback(url);
  if (photo.src) {
    return (
      <img
        src={photo.src}
        alt=""
        onError={photo.onError}
        referrerPolicy="no-referrer"
        className="h-16 w-16 shrink-0 rounded-2xl bg-surface-subtle object-cover"
      />
    );
  }
  return (
    <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent">
      <Icon name="user" size={32} strokeWidth={1.5} />
    </div>
  );
}
