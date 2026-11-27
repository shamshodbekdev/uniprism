import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";

import { Icon } from "@/components/icons";
import { Skeleton } from "@/components/ui/Skeleton";
import { Avatar } from "@/components/unispeak/Avatar";
import { SessionRow } from "@/components/unispeak/SessionRow";
import { ROUTES } from "@/lib/constants";
import { SECTIONS, type Quota, type SessionSummary } from "@/lib/unispeak";
import { unispeakService } from "@/services/unispeak";

const list = { hidden: {}, show: { transition: { staggerChildren: 0.05 } } };
const item = { hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } };

export default function UniSpeakHub() {
  const [quota, setQuota] = useState<Quota | null>(null);
  const [recent, setRecent] = useState<SessionSummary[] | null>(null);

  useEffect(() => {
    void unispeakService.quota().then(setQuota).catch(() => undefined);
    void unispeakService
      .sessions({ limit: 20 })
      .then(setRecent)
      .catch(() => setRecent([]));
  }, []);

  // Latest score per section, shown on its card.
  const lastScore = new Map<string, string>();
  for (const s of recent ?? []) {
    if (s.score_label && !lastScore.has(s.mode)) lastScore.set(s.mode, s.score_label);
  }

  return (
    <div className="space-y-5 pb-6">
      {/* Hero */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-3xl bg-accent-gradient p-5 text-white shadow-accent-lg"
      >
        <div className="absolute -right-8 -top-8 h-32 w-32 rounded-full bg-white/10" />
        <div className="absolute -bottom-12 left-16 h-28 w-28 rounded-full bg-white/10" />
        <div className="relative flex items-center gap-3">
          <div className="min-w-0 flex-1">
            <span className="inline-flex items-center gap-1 rounded-full bg-white/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider">
              <Icon name="mic" size={11} /> Live AI voice
            </span>
            <h1 className="mt-2 text-2xl font-bold">UniSpeak</h1>
            <p className="mt-1 text-sm leading-relaxed text-white/85">
              Talk out loud with a real-sounding AI and get an instant score with feedback.
            </p>
          </div>
          <Avatar emotion="happy" size={92} className="shrink-0" />
        </div>
        {quota?.unlimited && (
          <div className="relative mt-4 flex items-center gap-1.5 text-xs font-semibold">
            {quota.plan === "vip" ? (
              <>
                <Icon name="crown" size={13} /> VIP · unlimited sessions
              </>
            ) : (
              <>
                <Icon name="star-filled" size={13} /> Premium · unlimited sessions
              </>
            )}
          </div>
        )}
        {quota && !quota.unlimited && (
          <div className="relative mt-4">
            <div className="flex items-center justify-between text-xs font-semibold">
              <span>Today</span>
              <span>
                {quota.remaining} of {quota.limit} sessions left
              </span>
            </div>
            <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/25">
              <motion.div
                className="h-full rounded-full bg-white"
                initial={{ width: 0 }}
                animate={{ width: `${(quota.remaining / quota.limit) * 100}%` }}
                transition={{ duration: 0.8 }}
              />
            </div>
            <Link
              to={ROUTES.PREMIUM_CHECKOUT}
              className="mt-2 inline-flex items-center gap-1 text-xs font-bold underline-offset-2 hover:underline"
            >
              <Icon name="star-filled" size={12} /> Go unlimited with Premium
            </Link>
          </div>
        )}
      </motion.div>

      {/* VIP Club */}
      <Link
        to={ROUTES.VIP}
        className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 p-3.5 text-white shadow-sm active:scale-[0.99]"
      >
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white/20">
          <Icon name="crown" size={22} />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block text-[15px] font-semibold">VIP Club</span>
          <span className="block text-xs text-white/85">
            {quota?.plan === "vip"
              ? "Your mentor, exclusive materials and 1-on-1 support"
              : "Personal Mentor, exclusive materials, 1-on-1 support"}
          </span>
        </span>
        <Icon name="chevron-right" size={18} className="shrink-0 text-white/80" />
      </Link>

      {/* Sections */}
      <motion.div variants={list} initial="hidden" animate="show" className="space-y-2.5">
        {SECTIONS.map((section) => (
          <motion.div key={section.id} variants={item}>
            <Link
              to={`${ROUTES.UNISPEAK}/${section.id}`}
              className="flex items-center gap-3 rounded-2xl border border-border bg-surface-elevated p-3.5 shadow-sm transition-all hover:border-accent/40 active:scale-[0.99]"
            >
              <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br text-white shadow-sm ${section.gradient}`}>
                <Icon name={section.icon} size={22} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-[15px] font-semibold text-content-primary">{section.title}</span>
                <span className="block text-xs text-content-muted">{section.tagline}</span>
              </span>
              {lastScore.has(section.id) && (
                <span className="shrink-0 text-right">
                  <span className="block text-[10px] uppercase tracking-wider text-content-faint">Last</span>
                  <span className="block text-sm font-bold text-content-primary">{lastScore.get(section.id)}</span>
                </span>
              )}
              <Icon name="chevron-right" size={18} className="shrink-0 text-content-faint" />
            </Link>
          </motion.div>
        ))}
      </motion.div>

      {/* Recent */}
      <div>
        <div className="mb-2 flex items-center justify-between px-1">
          <h2 className="text-sm font-semibold text-content-primary">Recent sessions</h2>
          {recent && recent.length > 0 && (
            <Link to={ROUTES.UNISPEAK_HISTORY} className="text-xs font-semibold text-accent">
              See all
            </Link>
          )}
        </div>
        {recent === null ? (
          <div className="space-y-2">
            <Skeleton className="h-16 w-full rounded-2xl" />
            <Skeleton className="h-16 w-full rounded-2xl" />
          </div>
        ) : recent.length === 0 ? (
          <p className="rounded-2xl border border-dashed border-border p-5 text-center text-xs text-content-faint">
            Your scored sessions will appear here. Pick a section above to start.
          </p>
        ) : (
          <div className="space-y-2">
            {recent.slice(0, 3).map((s) => (
              <SessionRow key={s.id} session={s} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
