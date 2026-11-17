import { useState } from "react";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { FEATURE_COSTS, costLabel, spentSuffix } from "@/lib/constants";
import { useToastStore } from "@/store/toastStore";
import { extracurricularService } from "@/services/extracurricular";
import type { ExtracurricularResponse } from "@/types";

const COST = FEATURE_COSTS.EXTRACURRICULAR;
type Stage = "input" | "loading" | "result";

const BUDGETS = [
  { id: "none", label: "Free" },
  { id: "low", label: "Low" },
  { id: "medium", label: "Medium" },
  { id: "high", label: "High" },
] as const;

const DIFFICULTY_COLOR: Record<string, string> = {
  easy: "text-success bg-success/20",
  medium: "text-gold bg-gold-soft",
  hard: "text-danger bg-danger/20",
};

export default function Activities() {
  const user = useUserStore((s) => s.user);
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  const [stage, setStage] = useState<Stage>("input");
  const [interests, setInterests] = useState("");
  const [major, setMajor] = useState("");
  const [hours, setHours] = useState("10");
  const [budget, setBudget] = useState<"none" | "low" | "medium" | "high">("low");
  const [grade, setGrade] = useState("11th grade");
  const [result, setResult] = useState<ExtracurricularResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const hasEnoughCoins = (user?.coin_balance ?? 0) >= COST;
  const canDesign =
    interests.trim().length >= 3 &&
    major.trim().length >= 2 &&
    hasEnoughCoins;

  const design = async () => {
    if (!canDesign) return;
    setError(null);
    setStage("loading");

    try {
      const res = await extracurricularService.design({
        interests: interests.trim(),
        major: major.trim(),
        hours_per_week: parseInt(hours) || 10,
        budget,
        grade,
      });
      setResult(res);
      updateBalance(-res.coins_spent);
      setStage("result");
      showToast({
        type: "success",
        title: "Projects ready!",
        message: `${res.projects.length} ideas${spentSuffix(res.coins_spent)}`,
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

  // ============ INPUT ============
  if (stage === "input") {
    return (
      <div className="space-y-4">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Icon name="activity" size={24} strokeWidth={1.75} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-content-primary">
                Extracurricular Architect
              </h1>
              <p className="mt-0.5 text-xs text-content-muted">
                Get 3 real project ideas you can start in 30-90 days.
              </p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between">
            <p className="text-xs uppercase tracking-wider text-content-faint">
              Balance
            </p>
            <p className={`text-lg font-bold ${hasEnoughCoins ? "text-gold" : "text-danger"}`}>
              {user?.coin_balance ?? 0}
            </p>
          </div>
        </Card>

        <Card>
          <label className="text-sm font-medium text-content-primary">
            Your interests
          </label>
          <textarea
            value={interests}
            onChange={(e) => setInterests(e.target.value)}
            rows={3}
            placeholder="e.g. AI, robotics, climate change, community service..."
            className="mt-2 w-full resize-none rounded-xl border border-border bg-surface-subtle p-3 text-sm text-content-primary placeholder:text-content-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
        </Card>

        <Card>
          <label className="text-sm font-medium text-content-primary">
            Intended major
          </label>
          <input
            type="text"
            value={major}
            onChange={(e) => setMajor(e.target.value)}
            placeholder="Computer Science"
            className="input-base mt-2"
          />
        </Card>

        <Card>
          <p className="text-sm font-medium text-content-primary">
            Time & budget
          </p>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-content-muted">Hours / week</label>
              <input
                type="number"
                value={hours}
                onChange={(e) => setHours(e.target.value)}
                min="1"
                max="40"
                className="input-base mt-1"
              />
            </div>
            <div>
              <label className="text-xs text-content-muted">Grade</label>
              <input
                type="text"
                value={grade}
                onChange={(e) => setGrade(e.target.value)}
                className="input-base mt-1"
              />
            </div>
          </div>

          <p className="mt-3 text-xs text-content-muted">Budget</p>
          <div className="mt-1 grid grid-cols-4 gap-2">
            {BUDGETS.map((b) => (
              <button
                key={b.id}
                type="button"
                onClick={() => setBudget(b.id)}
                className={`rounded-xl border px-2 py-1.5 text-xs font-semibold transition-colors ${
                  budget === b.id
                    ? "border-accent bg-accent-soft text-accent"
                    : "border-border bg-surface-subtle text-content-muted"
                }`}
              >
                {b.label}
              </button>
            ))}
          </div>
        </Card>

        {error && (
          <Card>
            <p className="text-xs text-danger">{error}</p>
          </Card>
        )}

        <Button fullWidth disabled={!canDesign} onClick={design}>
          <Icon name="sparkles" size={16} />
          {!hasEnoughCoins
            ? `Need ${COST - (user?.coin_balance ?? 0)} more`
            : COST > 0
              ? `Design Projects (${costLabel(COST)})`
              : "Design Projects · Free"}
        </Button>
      </div>
    );
  }

  // ============ LOADING ============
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
              Designing 3 projects...
            </p>
            <p className="max-w-xs text-sm text-content-muted">
              Making them specific, achievable, and aligned with your goals.
            </p>
          </div>
        </Card>
      </div>
    );
  }

  // ============ RESULT ============
  if (stage === "result" && result) {
    return (
      <div className="space-y-4">
        <Card variant="glow">
          <p className="text-sm font-semibold text-content-primary">
            Your 3 project ideas
          </p>
          <p className="mt-1 text-xs text-content-muted">
            Start with the easiest — build momentum.
          </p>
        </Card>

        {result.projects.map((p, i) => (
          <motion.div
            key={p.title}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.1 }}
          >
            <Card>
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-semibold text-content-primary">
                    {i + 1}. {p.title}
                  </h3>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider ${DIFFICULTY_COLOR[p.difficulty] || "text-content-muted bg-surface-subtle"}`}>
                      {p.difficulty}
                    </span>
                    <span className="rounded-full bg-surface-subtle px-2 py-0.5 text-[10px] text-content-muted">
                      {p.timeline_days} days
                    </span>
                  </div>
                </div>
              </div>

              <p className="mt-3 text-sm text-content-muted">{p.summary}</p>

              <div className="mt-3 rounded-xl border border-border bg-surface-subtle p-3">
                <p className="text-xs font-semibold text-success">
                  🎯 Impact
                </p>
                <p className="mt-0.5 text-xs text-content-muted">{p.impact}</p>
              </div>

              <div className="mt-3">
                <p className="text-xs font-semibold text-content-primary">
                  Steps
                </p>
                <ol className="mt-2 space-y-1">
                  {p.steps.map((step, si) => (
                    <li key={si} className="flex gap-2 text-xs text-content-muted">
                      <span className="text-content-faint">{si + 1}.</span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="mt-3">
                <p className="text-xs font-semibold text-content-primary">
                  Resources
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {p.resources.map((r, ri) => (
                    <span
                      key={ri}
                      className="rounded-full bg-accent-soft px-2 py-0.5 text-[10px] text-accent"
                    >
                      {r}
                    </span>
                  ))}
                </div>
              </div>
            </Card>
          </motion.div>
        ))}

        <Card variant="glow">
          <div className="flex items-start gap-2">
            <Icon name="sparkles" size={16} className="text-gold mt-0.5 shrink-0" />
            <div>
              <p className="text-xs font-semibold text-gold">
                Positioning Tip
              </p>
              <p className="mt-1 text-sm text-content-muted">
                {result.positioning_tip}
              </p>
            </div>
          </div>
        </Card>

        <Button variant="secondary" fullWidth onClick={reset}>
          <Icon name="arrow-left" size={16} />
          Design More
        </Button>
      </div>
    );
  }

  return null;
}
