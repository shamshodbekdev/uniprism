import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useToastStore } from "@/store/toastStore";
import { useUserStore } from "@/store/userStore";
import { paymentService } from "@/services/paymentService";
import { formatSom, formatRelative } from "@/lib/format";
import {
  PLAN_DAYS,
  PLAN_PRICES,
  PREMIUM_PACKAGE_ID,
  VIP_PACKAGE_ID,
  planForPackage,
  type CoinPackage,
  type PaymentRequestPublic,
} from "@/types/payment";

const PACKAGES: CoinPackage[] = [
  { id: "pack_10", coins: 10, price: 10_000, label: "STARTER", tier: "starter" },
  { id: "pack_50", coins: 50, price: 40_000, label: "PRO", tier: "pro", bestseller: true },
  { id: "pack_100", coins: 100, price: 75_000, label: "MAX", tier: "max" },
];

const PREMIUM: CoinPackage = {
  id: PREMIUM_PACKAGE_ID,
  coins: 0,
  price: PLAN_PRICES.premium,
  label: "UNISPEAK PREMIUM",
  tier: "premium",
};
const VIP: CoinPackage = {
  id: VIP_PACKAGE_ID,
  coins: 0,
  price: PLAN_PRICES.vip,
  label: "UNISPEAK VIP",
  tier: "vip",
};

const PLAN_CARDS = [
  {
    pkg: PREMIUM,
    name: "Premium",
    headline: "Unlimited sessions, priority AI",
    perks: ["Unlimited UniSpeak sessions, all sections", "Priority AI: your scores come first"],
    icon: "star-filled" as const,
    className: "bg-gradient-to-br from-gold to-accent shadow-gold/30",
  },
  {
    pkg: VIP,
    name: "VIP",
    headline: "Everything in Premium, plus",
    perks: ["Personal AI Mentor", "Exclusive materials", "1-on-1 support", "Early access to new features"],
    icon: "crown" as const,
    className: "bg-gradient-to-br from-violet-600 to-fuchsia-600 shadow-fuchsia-500/30",
  },
];

const isPlan = (id: string) => planForPackage(id) !== null;
/** What a package / payment buys, e.g. "50 coins" or "UniSpeak VIP · 30 days". */
const packageTitle = (id: string, coins: number) => {
  const plan = planForPackage(id);
  if (plan === "vip") return `UniSpeak VIP · ${PLAN_DAYS} days`;
  if (plan === "premium") return `UniSpeak Premium · ${PLAN_DAYS} days`;
  return `${coins} coins`;
};

function premiumUntil(iso: string | null | undefined): string | null {
  if (!iso) return null;
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

const CARD_NUMBER = "6262 9102 3866 3363";
const CARD_HOLDER = "Islomov Alibek";
const CARD_TYPE = "Uzcard / Humo · Xalq Banki";

type ModalStage = "instructions" | "uploading" | "submitted";

export default function Shop() {
  const showToast = useToastStore((s) => s.show);
  const user = useUserStore((s) => s.user);
  const [params, setParams] = useSearchParams();
  const activePlan = user?.is_vip ? "vip" : user?.is_premium ? "premium" : "free";
  const activeUntil = activePlan !== "free" ? premiumUntil(user?.subscription_expires_at) : null;

  const [selectedPkg, setSelectedPkg] = useState<CoinPackage | null>(null);
  const [stage, setStage] = useState<ModalStage>("instructions");
  const [file, setFile] = useState<File | null>(null);
  const [note, setNote] = useState("");
  const [history, setHistory] = useState<PaymentRequestPublic[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);

  const loadHistory = async () => {
    try {
      setHistoryLoading(true);
      const data = await paymentService.listMyRequests(20, 0);
      setHistory(data.items);
    } catch {
      // ignore
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (user) loadHistory();
  }, [user]);

  // /shop?plan=premium|vip (bot /premium buttons, UniSpeak upsell) → open that checkout.
  useEffect(() => {
    const plan = params.get("plan");
    if (plan === "premium" || plan === "vip") {
      openModal(plan === "vip" ? VIP : PREMIUM);
      setParams({}, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  const openModal = (pkg: CoinPackage) => {
    setSelectedPkg(pkg);
    setStage("instructions");
    setFile(null);
    setNote("");
  };

  const closeModal = () => {
    setSelectedPkg(null);
    setStage("instructions");
    setFile(null);
    setNote("");
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    if (f.size > 5 * 1024 * 1024) {
      showToast({ type: "error", title: "File too large", message: "Maximum size is 5 MB." });
      return;
    }
    setFile(f);
  };

  const submitPayment = async () => {
    if (!selectedPkg || !file) return;
    try {
      setStage("uploading");
      const upload = await paymentService.uploadReceipt(file);
      await paymentService.createRequest(selectedPkg.id, upload.url);
      setStage("submitted");
      loadHistory();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed";
      showToast({ type: "error", title: "Error", message: msg });
      setStage("instructions");
    }
  };

  const copyCard = () => {
    navigator.clipboard.writeText(CARD_NUMBER.replace(/\s/g, ""));
    showToast({ type: "success", title: "Copied", message: "Card number copied to clipboard." });
  };

  return (
    <div className="space-y-5 pb-8">
      {/* Hero Section */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <Card variant="glow" className="relative overflow-hidden">
          <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-accent/10 blur-3xl" />
          <div className="relative flex items-center gap-4">
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-gold to-accent text-white shadow-lg shadow-gold/30">
              <Icon name="coin" size={32} strokeWidth={1.5} />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-accent">Coin Store</p>
              <h1 className="mt-1 text-2xl font-bold text-content-primary">Buy Coins</h1>
              <p className="mt-1 text-sm text-content-muted">Unlock AI-powered essay audits, profile assessments, and more.</p>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* Plans: Premium and VIP */}
      <div>
        <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">UniSpeak plans</h2>
        <div className="grid gap-3">
          {PLAN_CARDS.map((card, i) => {
            const tier = card.pkg.tier as "premium" | "vip";
            const current = activePlan === tier;
            // VIP already includes everything in Premium.
            const included = tier === "premium" && activePlan === "vip";
            const status = current
              ? `Active until ${activeUntil} · tap to add ${PLAN_DAYS} days`
              : included
                ? "Included in your VIP plan"
                : tier === "vip" && activePlan === "premium"
                  ? "Upgrade: your Premium days left carry over"
                  : `${formatSom(card.pkg.price)} / ${PLAN_DAYS} days`;
            return (
              <motion.button
                key={card.pkg.id}
                type="button"
                onClick={() => openModal(card.pkg)}
                disabled={included}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.08 }}
                whileTap={included ? undefined : { scale: 0.98 }}
                className={`relative w-full overflow-hidden rounded-3xl p-5 text-left text-white shadow-lg disabled:opacity-60 ${card.className}`}
              >
                <div className="absolute -right-8 -top-8 h-28 w-28 rounded-full bg-white/15" />
                {current && (
                  <span className="absolute right-3 top-3 rounded-full bg-white/25 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider">
                    Your plan
                  </span>
                )}
                <div className="relative flex items-start gap-4">
                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white/20 backdrop-blur-sm">
                    <Icon name={card.icon} size={28} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-[11px] font-bold uppercase tracking-widest text-white/85">{card.name}</p>
                    <p className="mt-0.5 text-lg font-extrabold leading-tight">
                      {formatSom(card.pkg.price)}
                      <span className="text-sm font-semibold text-white/80"> / month</span>
                    </p>
                    <p className="mt-1 text-xs font-semibold text-white/90">{card.headline}</p>
                    <ul className="mt-1.5 space-y-0.5">
                      {card.perks.map((perk) => (
                        <li key={perk} className="flex items-center gap-1.5 text-xs text-white/90">
                          <Icon name="check" size={12} strokeWidth={3} /> {perk}
                        </li>
                      ))}
                    </ul>
                    <p className="mt-2 text-[11px] font-semibold text-white/80">{status}</p>
                  </div>
                  {!included && (
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center self-center rounded-full bg-white/25">
                      <Icon name="chevron-right" size={20} />
                    </div>
                  )}
                </div>
              </motion.button>
            );
          })}
          <p className="px-1 text-[11px] text-content-faint">Free plan: 5 UniSpeak sessions a day, all sections.</p>
        </div>
      </div>

      {/* Packages */}
      <div className="grid gap-3">
        {PACKAGES.map((pkg, i) => (
          <motion.button
            key={pkg.id}
            type="button"
            onClick={() => openModal(pkg)}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.08 }}
            whileTap={{ scale: 0.98 }}
            className={`group relative w-full overflow-hidden rounded-3xl border p-5 text-left transition-all duration-300 ${
              pkg.bestseller
                ? "border-accent bg-gradient-to-br from-accent-soft to-gold-soft shadow-lg shadow-accent/10"
                : "border-border bg-surface-elevated hover:border-accent/40 hover:shadow-md"
            }`}
          >
            {pkg.bestseller && (
              <div className="absolute right-0 top-0 rounded-bl-2xl bg-accent px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-white">
                Most Popular
              </div>
            )}
            <div className="flex items-center gap-5">
              <div className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl ${pkg.bestseller ? "bg-white/40 backdrop-blur-sm" : "bg-gold-soft"}`}>
                <Icon name="coin" size={32} className="text-gold" strokeWidth={1.5} />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-bold uppercase tracking-widest text-content-muted">{pkg.label}</p>
                <p className="mt-1 text-3xl font-extrabold text-content-primary">
                  {pkg.coins} <span className="text-base font-medium text-content-muted">coins</span>
                </p>
                <p className="mt-1 text-sm font-medium text-accent">{formatSom(pkg.price)}</p>
              </div>
              <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full transition-transform group-hover:translate-x-1 ${pkg.bestseller ? "bg-accent text-white" : "bg-surface-subtle text-content-muted"}`}>
                <Icon name="chevron-right" size={20} />
              </div>
            </div>
          </motion.button>
        ))}
      </div>

      {/* Payment history */}
      <Card>
        <div className="mb-4 flex items-center gap-2">
          <Icon name="clock" size={18} className="text-accent" />
          <h2 className="text-sm font-bold uppercase tracking-wider text-content-primary">Payment History</h2>
        </div>
        {historyLoading ? (
          <div className="space-y-2">
            {[1, 2].map((i) => <div key={i} className="h-14 animate-pulse rounded-xl bg-surface-subtle" />)}
          </div>
        ) : history.length === 0 ? (
          <p className="py-4 text-center text-sm text-content-muted">No payment requests yet.</p>
        ) : (
          <div className="space-y-2">
            {history.map((p) => (
              <div key={p.id} className="flex items-center justify-between rounded-2xl border border-border bg-surface-subtle p-4">
                <div>
                  <p className="text-sm font-bold text-content-primary">{packageTitle(p.package_id, p.coins)}</p>
                  <p className="text-xs text-content-muted">{formatSom(p.amount_som)} · {formatRelative(p.created_at)}</p>
                </div>
                <span className={`rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-wider ${
                  p.status === "APPROVED" ? "bg-success-soft text-success"
                  : p.status === "REJECTED" ? "bg-danger-soft text-danger"
                  : "bg-gold-soft text-gold"
                }`}>
                  {p.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* FAQ */}
      <Card>
        <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-content-primary">FAQ</h3>
        <div className="space-y-4 text-sm">
          <div>
            <p className="font-semibold text-content-primary">How long does approval take?</p>
            <p className="mt-1 text-content-muted">Our team reviews payments within 1–2 hours.</p>
          </div>
          <div>
            <p className="font-semibold text-content-primary">Is it safe?</p>
            <p className="mt-1 text-content-muted">Yes. All receipts are reviewed manually by our admin team. Your data is secure.</p>
          </div>
        </div>
      </Card>

      {/* ========== FULL-SCREEN PAYMENT MODAL ========== */}
      <AnimatePresence>
        {selectedPkg && (
          <motion.div
            initial={{ opacity: 0, y: "100%" }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 300 }}
            className="fixed inset-0 z-50 flex flex-col bg-surface-primary"
          >
            {/* Header */}
            <div className="flex items-center gap-3 border-b border-border bg-surface-elevated px-4 py-3">
              <button onClick={closeModal} className="rounded-full p-2 text-content-muted hover:bg-surface-subtle">
                <Icon name="arrow-left" size={22} />
              </button>
              <div className="flex-1">
                <h2 className="text-base font-bold text-content-primary">
                  {planForPackage(selectedPkg.id) === "vip"
                    ? "Get UniSpeak VIP"
                    : isPlan(selectedPkg.id)
                      ? "Get UniSpeak Premium"
                      : "Top Up Balance"}
                </h2>
                <p className="text-xs text-content-muted">
                  {packageTitle(selectedPkg.id, selectedPkg.coins)} · {formatSom(selectedPkg.price)}
                </p>
              </div>
              {!isPlan(selectedPkg.id) && (
                <div className="rounded-full bg-gold-soft px-3 py-1.5 text-xs font-bold text-gold">
                  {user?.coin_balance ?? 0} coins
                </div>
              )}
            </div>

            {/* Scrollable content */}
            <div className="flex-1 overflow-y-auto px-4 py-6">
              {stage === "instructions" && (
                <div className="space-y-6">
                  {/* Steps */}
                  <div className="space-y-3">
                    {[
                      `Transfer ${formatSom(selectedPkg.price)} to the card below`,
                      "Take a screenshot of the receipt",
                      "Upload the receipt and submit your request",
                      "Admin will confirm your payment within 1–2 hours",
                    ].map((text, i) => (
                      <div key={i} className="flex items-start gap-3">
                        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent/10 text-xs font-bold text-accent">
                          {i + 1}
                        </div>
                        <p className="pt-1 text-sm text-content-muted">{text}</p>
                      </div>
                    ))}
                  </div>

                  {/* Card block */}
                  <div className="relative overflow-hidden rounded-3xl border border-gold/30 bg-gradient-to-br from-gold-soft via-surface-elevated to-accent-soft p-5 shadow-lg shadow-gold/10">
                    <div className="absolute -right-8 -top-8 h-24 w-24 rounded-full bg-gold/20 blur-2xl" />
                    <div className="relative">
                      <p className="text-[10px] font-bold uppercase tracking-[0.15em] text-content-muted">
                        Transfer to this card
                      </p>
                      <p className="mt-3 font-mono text-2xl font-extrabold tracking-wider text-content-primary">
                        {CARD_NUMBER}
                      </p>
                      <div className="mt-4 flex items-center justify-between">
                        <div>
                          <p className="text-sm font-bold text-content-primary">{CARD_HOLDER}</p>
                          <p className="mt-0.5 text-xs text-content-muted">{CARD_TYPE}</p>
                        </div>
                        <button
                          onClick={copyCard}
                          className="flex items-center gap-1.5 rounded-xl border border-gold/40 bg-white/60 px-3 py-2 text-xs font-semibold text-gold backdrop-blur-sm transition-all hover:bg-white/80"
                        >
                          <Icon name="copy" size={14} />
                          Copy
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Amount */}
                  <div>
                    <label className="mb-2 block text-xs font-bold uppercase tracking-wider text-content-muted">
                      Amount (UZS)
                    </label>
                    <div className="flex items-center rounded-2xl border border-border bg-surface-elevated px-4 py-3.5">
                      <span className="text-lg font-bold text-content-primary">{formatSom(selectedPkg.price)}</span>
                    </div>
                  </div>

                  {/* Note */}
                  <div>
                    <label className="mb-2 block text-xs font-bold uppercase tracking-wider text-content-muted">
                      Note (optional)
                    </label>
                    <textarea
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="e.g. Transferred via Payme at 12:30"
                      rows={2}
                      className="w-full resize-none rounded-2xl border border-border bg-surface-elevated px-4 py-3 text-sm text-content-primary placeholder:text-content-muted focus:border-accent focus:outline-none"
                    />
                  </div>

                  {/* Dropzone */}
                  <div>
                    <label className="mb-2 block text-xs font-bold uppercase tracking-wider text-content-muted">
                      Payment Receipt
                    </label>
                    <label className={`flex cursor-pointer flex-col items-center justify-center gap-3 rounded-3xl border-2 border-dashed p-8 transition-all ${
                      file ? "border-success/50 bg-success-soft/30" : "border-border bg-surface-subtle hover:border-accent/50"
                    }`}>
                      <div className={`flex h-14 w-14 items-center justify-center rounded-full ${
                        file ? "bg-success text-white" : "bg-accent/10 text-accent"
                      }`}>
                        <Icon name={file ? "check" : "plus"} size={24} strokeWidth={file ? 3 : 2} />
                      </div>
                      <div className="text-center">
                        <p className="text-sm font-bold text-content-primary">
                          {file ? file.name : "Tap to upload receipt"}
                        </p>
                        <p className="mt-1 text-xs text-content-muted">JPG, PNG, WEBP or PDF · Max 5 MB</p>
                      </div>
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp,application/pdf"
                        onChange={handleFileChange}
                        className="hidden"
                      />
                    </label>
                  </div>
                </div>
              )}

              {stage === "uploading" && (
                <div className="flex h-full flex-col items-center justify-center py-24">
                  <div className="h-14 w-14 animate-spin rounded-full border-4 border-accent border-t-transparent" />
                  <p className="mt-6 text-sm font-medium text-content-muted">Uploading your receipt...</p>
                </div>
              )}

              {stage === "submitted" && (
                <div className="flex h-full flex-col items-center justify-center py-16 text-center">
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ type: "spring", stiffness: 200 }}
                    className="flex h-24 w-24 items-center justify-center rounded-full bg-success-soft"
                  >
                    <Icon name="check" size={48} className="text-success" strokeWidth={3} />
                  </motion.div>
                  <h3 className="mt-6 text-2xl font-bold text-content-primary">Request Submitted!</h3>
                  <p className="mt-3 max-w-xs text-sm text-content-muted">
                    Our admin will verify your payment within 1–2 hours.{" "}
                    {planForPackage(selectedPkg.id) === "vip" ? (
                      <>Once approved, <b className="text-content-primary">UniSpeak VIP</b> unlocks unlimited sessions, your Personal Mentor, exclusive materials and 1-on-1 support for {PLAN_DAYS} days.</>
                    ) : isPlan(selectedPkg.id) ? (
                      <>Once approved, <b className="text-content-primary">UniSpeak Premium</b> unlocks unlimited sessions for {PLAN_DAYS} days.</>
                    ) : (
                      <>Once approved, <b className="text-content-primary">{selectedPkg.coins} coins</b> will be added to your balance.</>
                    )}
                  </p>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="border-t border-border bg-surface-elevated px-4 py-3">
              {stage === "instructions" && (
                <Button
                  fullWidth
                  onClick={submitPayment}
                  disabled={!file}
                  className="h-12 text-base"
                >
                  <Icon name="send" size={18} />
                  Submit Payment Request
                </Button>
              )}
              {stage === "submitted" && (
                <Button fullWidth onClick={closeModal} className="h-12 text-base">
                  Done
                </Button>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
