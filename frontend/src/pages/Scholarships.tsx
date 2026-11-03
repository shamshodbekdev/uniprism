import { useState } from "react";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";
import { scholarshipService } from "@/services/scholarship";
import type { ScholarshipMatchResponse } from "@/types";

const COST = 20;
type Stage = "input" | "loading" | "result";

const LEVELS = [
  { id: "bachelor", label: "Bachelor" },
  { id: "master", label: "Master" },
  { id: "phd", label: "PhD" },
  { id: "any", label: "Any" },
] as const;

export default function Scholarships() {
  const user = useUserStore((s) => s.user);
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  const [stage, setStage] = useState<Stage>("input");
  const [level, setLevel] = useState<"bachelor" | "master" | "phd" | "any">("bachelor");
  const [gpa, setGpa] = useState("");
  const [ielts, setIelts] = useState("");
  const [sat, setSat] = useState("");
  const [field, setField] = useState("");
  const [result, setResult] = useState<ScholarshipMatchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const hasEnoughCoins = (user?.coin_balance ?? 0) >= COST;
  const canSearch = gpa.trim() !== "" && hasEnoughCoins;

  const search = async () => {
    if (!canSearch) return;
    setError(null);
    setStage("loading");

    try {
      const res = await scholarshipService.match({
        level,
        gpa: parseFloat(gpa),
        ielts: ielts ? parseFloat(ielts) : null,
        sat_total: sat ? parseInt(sat) : null,
        field: field.trim() || "any",
      });
      setResult(res);
      updateBalance(-res.coins_spent);
      setStage("result");
      showToast({
        type: "success",
        title: "Scholarships matched!",
        message: `${res.matches.length} results · −${res.coins_spent} coins`,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setStage("input");
      showToast({ type: "error", title: "Failed", message: msg });
    }
  };

  const reset = () => {
    setStage("input");
    setResult(null);
    setError(null);
  };

  // INPUT
  if (stage === "input") {
    return (
      <div className="space-y-4">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Icon name="scholarship" size={24} strokeWidth={1.75} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-content-primary">
                Scholarship Matcher
              </h1>
              <p className="mt-0.5 text-xs text-content-muted">
                Find the best grants for your profile from 50+ programs.
              </p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Balance
              </p>
              <p className={`mt-1 text-lg font-bold ${hasEnoughCoins ? "text-gold" : "text-danger"}`}>
                {user?.coin_balance ?? 0}
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Cost
              </p>
              <p className="mt-1 text-lg font-bold text-content-primary">{COST}</p>
            </div>
          </div>
        </Card>

        {/* Level */}
        <Card>
          <p className="text-sm font-medium text-content-primary">Degree level</p>
          <div className="mt-2 grid grid-cols-4 gap-2">
            {LEVELS.map((l) => (
              <button
                key={l.id}
                type="button"
                onClick={() => setLevel(l.id)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold transition-colors ${
                  level === l.id
                    ? "border-accent bg-accent-soft text-accent"
                    : "border-border bg-surface-subtle text-content-muted"
                }`}
              >
                {l.label}
              </button>
            ))}
          </div>
        </Card>

        {/* Profile */}
        <Card>
          <p className="text-sm font-medium text-content-primary">Your profile</p>
          <div className="mt-3 space-y-3">
            <input
              type="number"
              value={gpa}
              onChange={(e) => setGpa(e.target.value)}
              placeholder="GPA (0-4.0) *"
              step="0.01"
              className="input-base"
            />
            <input
              type="number"
              value={ielts}
              onChange={(e) => setIelts(e.target.value)}
              placeholder="IELTS (0-9) — optional"
              step="0.5"
              className="input-base"
            />
            <input
              type="number"
              value={sat}
              onChange={(e) => setSat(e.target.value)}
              placeholder="SAT total — optional"
              className="input-base"
            />
            <input
              type="text"
              value={field}
              onChange={(e) => setField(e.target.value)}
              placeholder="Field (e.g. Computer Science, Medicine)"
              className="input-base"
            />
          </div>
        </Card>

        {error && (
          <Card>
            <p className="text-xs text-danger">{error}</p>
          </Card>
        )}

        <Button fullWidth disabled={!canSearch} onClick={search}>
          <Icon name="sparkles" size={16} />
          {hasEnoughCoins ? `Find Scholarships (${COST} coins)` : `Need ${COST - (user?.coin_balance ?? 0)} more`}
        </Button>
      </div>
    );
  }

  // LOADING
  if (stage === "loading") {
    return (
      <div className="space-y-4">
        <Card>
          <div className="flex flex-col items-center gap-4 py-10 text-center">
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
              className="relative h-16 w-16"
            >
              <div className="absolute inset-0 rounded-full border-2 border-accent/30" />
              <div className="absolute inset-0 rounded-full border-t-2 border-accent" />
            </motion.div>
            <p className="text-base font-semibold text-content-primary">
              Matching scholarships...
            </p>
            <p className="max-w-xs text-sm text-content-muted">
              Comparing your profile to 50+ programs.
            </p>
          </div>
        </Card>
      </div>
    );
  }

  // RESULT
  if (stage === "result" && result) {
    return (
      <div className="space-y-4">
        <Card variant="glow">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-success/20 text-success">
              <Icon name="success" size={20} strokeWidth={2} />
            </div>
            <div>
              <p className="text-sm font-semibold text-content-primary">
                {result.matches.length} scholarships found
              </p>
              <p className="text-xs text-content-muted">
                From {result.total_candidates} candidates
              </p>
            </div>
          </div>
        </Card>

        {result.matches.map((m, i) => (
          <motion.div
            key={m.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
          >
            <Card>
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-semibold text-content-primary">
                    {m.name}
                  </h3>
                  <p className="mt-0.5 text-xs text-content-muted">
                    {m.country} · {m.level}
                  </p>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-lg font-bold text-gold">{m.match_score}</p>
                  <p className="text-[10px] uppercase tracking-wider text-content-faint">
                    Match
                  </p>
                </div>
              </div>

              <p className="mt-2 text-xs text-content-muted">{m.description}</p>

              <div className="mt-3 flex flex-wrap gap-2 text-xs">
                <span className="rounded-full bg-gold-soft px-2 py-0.5 text-gold">
                  {typeof m.amount_usd === "number" ? `$${m.amount_usd.toLocaleString()}` : "Full funding"}
                </span>
                <span className="rounded-full bg-surface-subtle px-2 py-0.5 text-content-muted">
                  Deadline: {m.deadline}
                </span>
                {m.eligible && (
                  <span className="rounded-full bg-success/20 px-2 py-0.5 text-success">
                    ✓ Eligible
                  </span>
                )}
              </div>

              <p className="mt-2 text-xs italic text-content-faint">
                {m.reason}
              </p>

              <a
                href={m.link}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-accent hover:underline"
              >
                Apply now
                <Icon name="arrow-right" size={12} />
              </a>
            </Card>
          </motion.div>
        ))}

        <Button variant="secondary" fullWidth onClick={reset}>
          <Icon name="arrow-left" size={16} />
          New Search
        </Button>
      </div>
    );
  }

  return null;
}