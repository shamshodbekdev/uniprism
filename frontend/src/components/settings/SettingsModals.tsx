import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import { formatBytes, getClearableCacheStats, type CacheStats } from "@/lib/localCache";
import { SUPPORT_TELEGRAM_URL } from "@/lib/constants";
import { telegram } from "@/lib/telegram";

import { FAQ, type LegalDoc } from "./content";

/* ------------------------------------------------------------------ */
/* Help Center                                                         */
/* ------------------------------------------------------------------ */

export function HelpCenterModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const [open, setOpen] = useState<number | null>(0);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Help Center"
      description="Answers to the most common questions."
    >
      <div className="space-y-2">
        {FAQ.map((item, i) => {
          const expanded = open === i;
          return (
            <div
              key={item.q}
              className={`overflow-hidden rounded-xl border transition-colors ${
                expanded ? "border-accent/30 bg-accent-soft/40" : "border-border bg-surface-elevated"
              }`}
            >
              <button
                type="button"
                onClick={() => setOpen(expanded ? null : i)}
                aria-expanded={expanded}
                className="flex w-full items-center justify-between gap-3 px-3.5 py-3 text-left"
              >
                <span className="text-sm font-semibold text-content-primary">{item.q}</span>
                <motion.span
                  animate={{ rotate: expanded ? 180 : 0 }}
                  transition={{ duration: 0.2 }}
                  className="shrink-0 text-content-faint"
                >
                  <Icon name="chevron-down" size={16} strokeWidth={2} />
                </motion.span>
              </button>
              <AnimatePresence initial={false}>
                {expanded && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
                  >
                    <p className="px-3.5 pb-3.5 text-xs leading-relaxed text-content-muted">
                      {item.a}
                    </p>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          );
        })}
      </div>

      <div className="mt-4 rounded-xl border border-border bg-surface-subtle p-3.5">
        <p className="text-xs font-semibold text-content-primary">Still need help?</p>
        <p className="mt-0.5 text-xs text-content-muted">Our team replies on Telegram.</p>
        <Button
          size="sm"
          className="mt-3"
          fullWidth
          leftIcon={<Icon name="send" size={14} strokeWidth={2} />}
          onClick={() => telegram.openTelegramLink(SUPPORT_TELEGRAM_URL)}
        >
          Message support
        </Button>
      </div>
    </Modal>
  );
}

/* ------------------------------------------------------------------ */
/* Legal (Terms / Privacy)                                             */
/* ------------------------------------------------------------------ */

export function LegalModal({ doc, onClose }: { doc: LegalDoc | null; onClose: () => void }) {
  return (
    <Modal
      isOpen={doc !== null}
      onClose={onClose}
      title={doc?.title}
      description={doc ? `Last updated: ${doc.updated}` : undefined}
      size="lg"
    >
      {doc && (
        <article className="space-y-4">
          <p className="text-sm leading-relaxed text-content-primary">{doc.intro}</p>
          {doc.sections.map((s) => (
            <section key={s.heading}>
              <h3 className="text-sm font-bold text-content-primary">{s.heading}</h3>
              <p className="mt-1 text-xs leading-relaxed text-content-muted">{s.body}</p>
            </section>
          ))}
          <Button variant="secondary" fullWidth onClick={onClose}>
            Got it
          </Button>
        </article>
      )}
    </Modal>
  );
}

/* ------------------------------------------------------------------ */
/* Clear cache                                                         */
/* ------------------------------------------------------------------ */

interface ClearCacheModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function ClearCacheModal({ isOpen, onClose, onConfirm }: ClearCacheModalProps) {
  const [stats, setStats] = useState<CacheStats>({ items: 0, bytes: 0 });

  useEffect(() => {
    if (isOpen) setStats(getClearableCacheStats());
  }, [isOpen]);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Clear cache?"
      description="Free up space on this device. You'll stay signed in."
      size="sm"
    >
      <div className="rounded-xl border border-border bg-surface-subtle p-3.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-content-muted">Cached data</span>
          <span className="font-mono font-semibold text-content-primary">
            {stats.items} {stats.items === 1 ? "item" : "items"} · {formatBytes(stats.bytes)}
          </span>
        </div>
      </div>

      <ul className="mt-3 space-y-2">
        <Bullet icon="delete" tone="danger" text="AI Chat history and saved deadlines" />
        <Bullet icon="check" tone="success" text="Your account, coins and essays stay safe" />
        <Bullet icon="check" tone="success" text="You stay signed in; your theme is kept" />
      </ul>

      <div className="mt-5 grid grid-cols-2 gap-2">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button onClick={onConfirm} disabled={stats.items === 0}>
          {stats.items === 0 ? "Nothing to clear" : "Clear cache"}
        </Button>
      </div>
    </Modal>
  );
}

function Bullet({
  icon,
  text,
  tone,
}: {
  icon: IconName;
  text: string;
  tone: "danger" | "success";
}) {
  return (
    <li className="flex items-start gap-2.5 text-xs text-content-primary">
      <span
        className={`mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-md ${
          tone === "danger" ? "bg-danger-soft text-danger" : "bg-success-soft text-success"
        }`}
      >
        <Icon name={icon} size={12} strokeWidth={2.25} />
      </span>
      <span className="leading-5">{text}</span>
    </li>
  );
}

/* ------------------------------------------------------------------ */
/* Delete account                                                      */
/* ------------------------------------------------------------------ */

const CONFIRM_WORD = "DELETE";

interface DeleteAccountModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => Promise<void>;
  coinBalance: number;
}

export function DeleteAccountModal({
  isOpen,
  onClose,
  onConfirm,
  coinBalance,
}: DeleteAccountModalProps) {
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const armed = typed.trim().toUpperCase() === CONFIRM_WORD;

  useEffect(() => {
    if (!isOpen) {
      setTyped("");
      setBusy(false);
    }
  }, [isOpen]);

  const handleConfirm = async () => {
    if (!armed || busy) return;
    setBusy(true);
    telegram.hapticNotify("warning");
    try {
      await onConfirm();
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={busy ? () => {} : onClose}
      showClose={!busy}
      title="Delete your account?"
      size="sm"
    >
      <div className="flex items-start gap-3 rounded-xl border border-danger/30 bg-danger-soft p-3.5">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-danger text-white">
          <Icon name="warning" size={18} strokeWidth={2} />
        </span>
        <div>
          <p className="text-sm font-bold text-danger">This cannot be undone</p>
          <p className="mt-0.5 text-xs leading-relaxed text-content-primary">
            Your account and all of its data will be permanently erased from UniPrism.
          </p>
        </div>
      </div>

      <ul className="mt-4 space-y-2">
        <Bullet
          icon="coin"
          tone="danger"
          text={`Your ${coinBalance.toLocaleString("en-US")} coin balance and transaction history`}
        />
        <Bullet icon="essay" tone="danger" text="Essay audits, quiz results and payment receipts" />
        <Bullet icon="friend" tone="danger" text="Friends, messages, ratings and referral history" />
      </ul>

      <label className="mt-5 block">
        <span className="text-xs text-content-muted">
          Type <span className="font-mono font-bold text-danger">{CONFIRM_WORD}</span> to confirm
        </span>
        <input
          type="text"
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          disabled={busy}
          autoCapitalize="characters"
          autoComplete="off"
          autoCorrect="off"
          spellCheck={false}
          placeholder={CONFIRM_WORD}
          className="mt-1.5 h-11 w-full rounded-xl border border-border bg-surface-primary px-3.5 font-mono text-sm tracking-widest text-content-primary placeholder:text-content-faint focus:border-danger focus:outline-none focus:ring-2 focus:ring-danger/20"
        />
      </label>

      <div className="mt-5 grid grid-cols-2 gap-2">
        <Button variant="secondary" onClick={onClose} disabled={busy}>
          Keep account
        </Button>
        <Button variant="danger" onClick={handleConfirm} disabled={!armed} isLoading={busy}>
          {busy ? "Deleting…" : "Delete forever"}
        </Button>
      </div>
    </Modal>
  );
}
