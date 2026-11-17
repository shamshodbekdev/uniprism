import { useEffect, useState, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";
import { walletService } from "@/services/walletService";
import { ROUTES } from "@/lib/constants";
import { formatCoins, formatRelative } from "@/lib/format";
import type { Transaction, WalletSummary } from "@/types/wallet";

type TxType = "earn" | "spend";

const REASON_META: Record<string, { label: string; icon: IconName; type: TxType }> = {
  PURCHASE_10: { label: "Purchase (10 coins)", icon: "purchase", type: "earn" },
  PURCHASE_50: { label: "Purchase (50 coins)", icon: "purchase", type: "earn" },
  PURCHASE_100: { label: "Purchase (100 coins)", icon: "purchase", type: "earn" },
  REFERRAL: { label: "Referral bonus", icon: "friend", type: "earn" },
  ESSAY_AUDIT: { label: "Essay Audit", icon: "essay", type: "spend" },
  MATCH_RATE: { label: "Match Rate", icon: "match", type: "spend" },
  GRANT_LIST: { label: "Grant List", icon: "scholarship", type: "spend" },
  FLASH_QUIZ: { label: "Flash Quiz win", icon: "quiz", type: "earn" },
  FACULTY_CONNECT: { label: "Faculty Connect", icon: "target", type: "spend" },
  INTERVIEW_EVAL: { label: "Interview Eval", icon: "interview", type: "spend" },
  EXTRACURRICULAR: { label: "Extracurricular", icon: "activity", type: "spend" },
  MATCH_ASSESSMENT: { label: "Match Assessment", icon: "match", type: "spend" },
  SCHOLARSHIP_MATCH: { label: "Scholarship Match", icon: "scholarship", type: "spend" },
  ADMIN_GRANT: { label: "Bonus from UniPrism", icon: "coin", type: "earn" },
  ADMIN_DEDUCT: { label: "Balance adjustment", icon: "coin", type: "spend" },
  PROMO_CODE: { label: "Promo code", icon: "coin", type: "earn" },
};

function getReasonMeta(reason: string) {
  return REASON_META[reason] ?? { label: reason, icon: "coin" as IconName, type: "earn" as TxType };
}

type Filter = "all" | "earn" | "spend";

export default function Wallet() {
  const user = useUserStore((s) => s.user);
  const navigate = useNavigate();
  const showToast = useToastStore((s) => s.show);

  const [filter, setFilter] = useState<Filter>("all");
  const [summary, setSummary] = useState<WalletSummary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        setLoading(true);
        const [sum, txs] = await Promise.all([
          walletService.getSummary(),
          walletService.listTransactions(100, 0),
        ]);
        if (cancelled) return;
        setSummary(sum);
        setTransactions(txs.items);
      } catch (err) {
        if (cancelled) return;
        const msg = err instanceof Error ? err.message : "Failed to load wallet";
        showToast({ type: "error", title: "Error", message: msg });
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    if (user) load();
    return () => { cancelled = true; };
  }, [user, showToast]);

  const filtered = useMemo(() => {
    if (filter === "all") return transactions;
    return transactions.filter((tx) => getReasonMeta(tx.reason).type === filter);
  }, [transactions, filter]);

  const totalEarned = summary?.total_earned ?? 0;
  const totalSpent = summary?.total_spent ?? 0;
  const balance = summary?.coin_balance ?? user?.coin_balance ?? 0;

  return (
    <div className="space-y-4 pb-6">
      {/* ===== BALANCE HERO ===== */}
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
        <Card variant="glow" className="relative overflow-hidden">
          <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-gold/20 blur-3xl" />
          <div className="relative">
            <p className="text-xs font-semibold uppercase tracking-widest text-content-muted">
              Wallet Balance
            </p>
            <div className="mt-2 flex items-baseline gap-2">
              <Icon name="coin" size={32} strokeWidth={1.75} className="text-gold" />
              <span className="text-4xl font-extrabold text-gold">{balance}</span>
              <span className="text-sm text-content-muted">coins</span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-2">
              <div className="rounded-xl border border-border bg-surface-elevated/60 p-3">
                <div className="flex items-center gap-1.5 text-xs text-content-muted">
                  <Icon name="earn" size={12} className="text-success" />
                  <span>Earned</span>
                </div>
                <p className="mt-1 text-sm font-bold text-success">
                  +{formatCoins(totalEarned)}
                </p>
              </div>
              <div className="rounded-xl border border-border bg-surface-elevated/60 p-3">
                <div className="flex items-center gap-1.5 text-xs text-content-muted">
                  <Icon name="spend" size={12} className="text-danger" />
                  <span>Spent</span>
                </div>
                <p className="mt-1 text-sm font-bold text-danger">
                  −{formatCoins(totalSpent)}
                </p>
              </div>
            </div>

            <div className="mt-4 flex gap-2">
              <Button size="sm" fullWidth onClick={() => navigate(ROUTES.SHOP)}>
                <Icon name="shop" size={16} />
                Buy Coins
              </Button>
              <Button size="sm" variant="secondary" fullWidth onClick={() => navigate(ROUTES.REFERRAL)}>
                <Icon name="friend" size={16} />
                Referral
              </Button>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* ===== TRANSACTIONS ===== */}
      <Card>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Icon name="transaction" size={16} className="text-accent" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-content-primary">
              Transactions
            </h2>
          </div>
          <span className="text-xs text-content-muted">{filtered.length} total</span>
        </div>

        {/* Filters */}
        <div className="mt-3 flex gap-2">
          {(
            [
              { id: "all", label: "All" },
              { id: "earn", label: "Earned" },
              { id: "spend", label: "Spent" },
            ] as const
          ).map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setFilter(f.id)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === f.id
                  ? "bg-accent text-white shadow-sm"
                  : "bg-surface-subtle text-content-muted hover:text-content-primary"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {/* List */}
        <div className="mt-3 space-y-2">
          {loading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-16 animate-pulse rounded-xl bg-surface-subtle" />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="py-8 text-center">
              <Icon name="transaction" size={32} className="mx-auto text-content-faint mb-2" />
              <p className="text-sm text-content-muted">No transactions in this category.</p>
            </div>
          ) : (
            <AnimatePresence initial={false}>
              {filtered.map((tx, i) => {
                const meta = getReasonMeta(tx.reason);
                const isEarn = tx.amount > 0;
                return (
                  <motion.div
                    key={tx.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.03, duration: 0.2 }}
                    className="flex items-center gap-3 rounded-xl border border-border bg-surface-subtle p-3"
                  >
                    <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                      isEarn ? "bg-success-soft text-success" : "bg-surface-elevated text-content-primary"
                    }`}>
                      <Icon name={meta.icon} size={18} strokeWidth={1.75} />
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-content-primary truncate">{meta.label}</p>
                      <p className="text-xs text-content-muted">{formatRelative(tx.created_at)}</p>
                    </div>
                    <span className={`text-sm font-bold ${isEarn ? "text-success" : "text-danger"}`}>
                      {isEarn ? "+" : "−"}{Math.abs(tx.amount)}
                    </span>
                  </motion.div>
                );
              })}
            </AnimatePresence>
          )}
        </div>
      </Card>

      {/* ===== HOW TO EARN ===== */}
      <Card>
        <div className="flex items-center gap-2 mb-3">
          <Icon name="sparkles" size={16} className="text-accent" />
          <h2 className="text-sm font-bold uppercase tracking-wider text-content-primary">
            How to earn coins
          </h2>
        </div>
        <ul className="space-y-2 text-xs text-content-muted">
          <li className="flex items-center gap-2">
            <Icon name="friend" size={14} className="text-gold" />
            <span><b className="text-content-primary">+25</b> for each friend invited</span>
          </li>
          <li className="flex items-center gap-2">
            <Icon name="quiz" size={14} className="text-accent" />
            <span><b className="text-content-primary">+2</b> for winning Flash Quiz</span>
          </li>
          <li className="flex items-center gap-2">
            <Icon name="flame" size={14} className="text-danger" />
            <span><b className="text-content-primary">+1</b> per day streak (7+ days)</span>
          </li>
        </ul>
      </Card>
    </div>
  );
}
