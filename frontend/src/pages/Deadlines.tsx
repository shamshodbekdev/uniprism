import { useState, useMemo, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon } from "@/components/icons";
import { DEADLINES } from "@/data/deadlines";

const FAVORITES_KEY = "uniprism:deadline-favorites";

function loadFavorites(): string[] {
  try {
    const raw = localStorage.getItem(FAVORITES_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveFavorites(slugs: string[]) {
  try {
    localStorage.setItem(FAVORITES_KEY, JSON.stringify(slugs));
  } catch {
    // ignore
  }
}

function daysUntil(dateStr: string): number {
  return Math.ceil((new Date(dateStr).getTime() - Date.now()) / (1000 * 60 * 60 * 24));
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function urgencyBg(days: number): string {
  if (days < 0) return "bg-surface-subtle text-content-faint";
  if (days <= 7) return "bg-danger-soft text-danger";
  if (days <= 30) return "bg-warning-soft text-warning";
  return "bg-success-soft text-success";
}

function urgencyLabel(days: number): string {
  if (days < 0) return "Closed";
  if (days === 0) return "TODAY";
  if (days === 1) return "Tomorrow";
  if (days <= 7) return `${days}d left`;
  if (days <= 30) return `${days}d left`;
  return `${days}d`;
}

const COUNTRY_FLAGS: Record<string, string> = {
  US: "🇺🇸",
  GB: "🇬🇧",
  CH: "🇨🇭",
  SG: "🇸🇬",
  CA: "🇨🇦",
};

export default function Deadlines() {
  const [search, setSearch] = useState("");
  const [favorites, setFavorites] = useState<string[]>(loadFavorites);
  const [showFavoritesOnly, setShowFavoritesOnly] = useState(false);

  useEffect(() => {
    saveFavorites(favorites);
  }, [favorites]);

  const filtered = useMemo(() => {
    let list = DEADLINES;
    if (search) {
      list = list.filter((d) =>
        d.university_name.toLowerCase().includes(search.toLowerCase()),
      );
    }
    if (showFavoritesOnly) {
      list = list.filter((d) => favorites.includes(d.university_slug));
    }
    return [...list].sort((a, b) => {
      const aMin = Math.min(
        ...[a.rounds.ea, a.rounds.ed, a.rounds.rd]
          .filter(Boolean)
          .map((d) => daysUntil(d as string)),
      );
      const bMin = Math.min(
        ...[b.rounds.ea, b.rounds.ed, b.rounds.rd]
          .filter(Boolean)
          .map((d) => daysUntil(d as string)),
      );
      return aMin - bMin;
    });
  }, [search, favorites, showFavoritesOnly]);

  const toggleFavorite = (slug: string) => {
    setFavorites((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug],
    );
  };

  // Find the closest deadline overall
  const nextDeadline = useMemo(() => {
    let min = Infinity;
    let target: { name: string; days: number } | null = null;
    DEADLINES.forEach((d) => {
      [d.rounds.ea, d.rounds.ed, d.rounds.rd].filter(Boolean).forEach((date) => {
        const days = daysUntil(date as string);
        if (days >= 0 && days < min) {
          min = days;
          target = { name: d.university_name, days };
        }
      });
    });
    return target as { name: string; days: number } | null;
  }, []);

  return (
    <div className="space-y-4 pb-6">
      {/* Hero */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <Card variant="glow" className="relative overflow-hidden">
          <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-accent/10 blur-3xl" />
          <div className="relative flex items-start gap-3">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-accent to-accent/60 text-white shadow-lg shadow-accent/30">
              <Icon name="deadline" size={28} strokeWidth={1.75} />
            </div>
            <div className="flex-1">
              <p className="text-xs font-semibold uppercase tracking-widest text-accent">
                Application Deadlines
              </p>
              <h1 className="mt-1 text-2xl font-bold text-content-primary">
                Stay on Track
              </h1>
              <p className="mt-1 text-sm text-content-muted">
                Track EA, ED, and RD deadlines from the world's top universities.
              </p>
            </div>
          </div>

          {nextDeadline && (
            <div className="relative mt-4 rounded-xl border border-accent/30 bg-accent/5 p-3">
              <div className="flex items-center gap-2 text-xs">
                <Icon name="clock" size={14} className="text-accent" />
                <span className="text-content-muted">Next:</span>
                <span className="font-bold text-content-primary truncate">
                  {nextDeadline.name}
                </span>
                <span className={`ml-auto rounded-full px-2 py-0.5 font-bold ${urgencyBg(nextDeadline.days)}`}>
                  {urgencyLabel(nextDeadline.days)}
                </span>
              </div>
            </div>
          )}

          <div className="relative mt-3 flex gap-4 text-xs">
            <div>
              <p className="text-content-faint uppercase tracking-wider">Total</p>
              <p className="mt-0.5 text-lg font-bold text-content-primary">{DEADLINES.length}</p>
            </div>
            <div>
              <p className="text-content-faint uppercase tracking-wider">Saved</p>
              <p className="mt-0.5 text-lg font-bold text-gold">{favorites.length}</p>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* Search + Favorites toggle */}
      <div className="flex gap-2">
        <div className="relative flex-1">
          <Icon name="search" size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-content-faint" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search university..."
            className="w-full rounded-xl border border-border bg-surface-elevated pl-9 pr-3 py-2.5 text-sm text-content-primary placeholder:text-content-muted focus:border-accent focus:outline-none"
          />
        </div>
        <button
          type="button"
          onClick={() => setShowFavoritesOnly((v) => !v)}
          className={`flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition-colors ${
            showFavoritesOnly
              ? "border-gold bg-gold-soft text-gold"
              : "border-border bg-surface-elevated text-content-muted hover:text-content-primary"
          }`}
        >
          <Icon name={favorites.length > 0 ? "star" : "star"} size={14} />
          {favorites.length}
        </button>
      </div>

      {/* List */}
      {filtered.length === 0 ? (
        <Card>
          <div className="py-10 text-center">
            <Icon name="search" size={40} className="mx-auto text-content-faint mb-3" strokeWidth={1.5} />
            <p className="text-sm text-content-muted">
              {showFavoritesOnly
                ? "No saved universities yet."
                : "No universities match your search."}
            </p>
          </div>
        </Card>
      ) : (
        <div className="space-y-3">
          <AnimatePresence initial={false}>
            {filtered.map((d, i) => {
              const isFav = favorites.includes(d.university_slug);
              const rounds: { label: string; date: string; short: string }[] = [];
              if (d.rounds.ea) rounds.push({ label: "Early Action", date: d.rounds.ea, short: "EA" });
              if (d.rounds.ed) rounds.push({ label: "Early Decision", date: d.rounds.ed, short: "ED" });
              rounds.push({ label: "Regular Decision", date: d.rounds.rd, short: "RD" });

              return (
                <motion.div
                  key={d.university_slug}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ delay: i * 0.03, duration: 0.25 }}
                >
                  <Card className="overflow-hidden">
                    <div className="flex items-start justify-between gap-3 p-4">
                      <div className="flex items-center gap-3">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-surface-subtle text-2xl">
                          {COUNTRY_FLAGS[d.country_code] ?? "🌍"}
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-content-primary leading-tight">
                            {d.university_name}
                          </p>
                          <p className="text-xs text-content-muted mt-0.5">{d.country}</p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleFavorite(d.university_slug)}
                        aria-label="Save"
                        className={`shrink-0 rounded-full p-2 transition-colors ${
                          isFav ? "text-gold" : "text-content-faint hover:text-gold"
                        }`}
                      >
                        <Icon name={isFav ? "star" : "star"} size={18} strokeWidth={isFav ? 2.5 : 1.75} />
                      </button>
                    </div>

                    <div className="border-t border-border bg-surface-subtle/40 px-4 py-3 space-y-2">
                      {rounds.map((r) => {
                        const days = daysUntil(r.date);
                        return (
                          <div key={r.label} className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <span className="rounded-md bg-surface-elevated px-1.5 py-0.5 text-[10px] font-bold text-content-muted">
                                {r.short}
                              </span>
                              <span className="text-xs text-content-muted">{r.label}</span>
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-medium text-content-primary">
                                {formatDate(r.date)}
                              </span>
                              <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${urgencyBg(days)}`}>
                                {urgencyLabel(days)}
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </Card>
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}

      {/* Info */}
      <Card>
        <div className="flex items-start gap-2">
          <Icon name="bell" size={16} className="mt-0.5 shrink-0 text-accent" />
          <p className="text-xs text-content-muted">
            <b className="text-content-primary">Coming soon:</b> Bot sends you a reminder <b className="text-accent">1 week before</b> each saved deadline.
          </p>
        </div>
      </Card>
    </div>
  );
}
