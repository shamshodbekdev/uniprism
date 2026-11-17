import { useState } from "react";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { FEATURE_COSTS, spentSuffix } from "@/lib/constants";
import { useToastStore } from "@/store/toastStore";
import { essayService } from "@/services/essay";
import type { EssayAuditResponse } from "@/types";

const COST = FEATURE_COSTS.ESSAY_AUDIT;
type Stage = "input" | "analyzing" | "result";

function scoreColor(score: number): string {
  if (score >= 85) return "text-success";
  if (score >= 70) return "text-gold";
  return "text-danger";
}

function scoreLabel(score: number): string {
  if (score >= 90) return "Exceptional · Ivy level";
  if (score >= 80) return "Strong · Competitive";
  if (score >= 70) return "Good · Needs polish";
  if (score >= 60) return "Average · Major work";
  return "Weak · Rewrite needed";
}

export default function EssayAudit() {
  const user = useUserStore((s) => s.user);
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  const [stage, setStage] = useState<Stage>("input");
  const [text, setText] = useState("");
  const [result, setResult] = useState<EssayAuditResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const hasEnoughCoins = (user?.coin_balance ?? 0) >= COST;
  const canAnalyze = wordCount >= 50 && hasEnoughCoins;

  const analyze = async () => {
    if (!canAnalyze) return;
    setError(null);
    setStage("analyzing");

    try {
      const audit = await essayService.audit({ essay_text: text });
      setResult(audit);
      updateBalance(-audit.coins_spent);
      setStage("result");
      showToast({
        type: "success",
        title: "Analysis complete!",
        message: `Score: ${audit.overall_score}/100${spentSuffix(audit.coins_spent)}`,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setStage("input");
      showToast({
        type: "error",
        title: "Analysis failed",
        message: msg,
      });
    }
  };

  const reset = () => {
    setStage("input");
    setText("");
    setResult(null);
    setError(null);
  };

  // ============================================================
  // INPUT
  // ============================================================
  if (stage === "input") {
    return (
      <div className="space-y-4">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Icon name="essay" size={24} strokeWidth={1.75} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-content-primary">
                Essay Audit
              </h1>
              <p className="mt-0.5 text-xs text-content-muted">
                AI-powered feedback on your Common App essay.
              </p>
            </div>
          </div>
        </Card>

        {/* Balance */}
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Your balance
              </p>
              <div className="mt-1 flex items-center gap-1.5">
                <Icon
                  name="coin"
                  size={20}
                  strokeWidth={1.75}
                  className={hasEnoughCoins ? "text-gold" : "text-danger"}
                />
                <p
                  className={`text-lg font-bold ${
                    hasEnoughCoins ? "text-gold" : "text-danger"
                  }`}
                >
                  {user?.coin_balance ?? 0}
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Cost
              </p>
              <div className="mt-1 flex items-center justify-end gap-1.5">
                <p className="text-lg font-bold text-content-primary">
                  {COST}
                </p>
                <Icon name="coin" size={16} className="text-gold" />
              </div>
            </div>
          </div>
        </Card>

        {/* Textarea */}
        <Card>
          <label className="text-sm font-medium text-content-primary">
            Paste your essay
          </label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={12}
            placeholder="Start typing or paste your Common App essay..."
            className="mt-2 w-full resize-none rounded-xl border border-border bg-surface-subtle p-3 text-sm text-content-primary placeholder:text-content-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <div className="mt-2 flex items-center justify-between text-xs">
            <span
              className={
                wordCount < 50 ? "text-content-faint" : "text-content-muted"
              }
            >
              {wordCount} / 650 words
            </span>
            <span className="text-content-faint">Minimum 50 words</span>
          </div>
        </Card>

        {/* Error */}
        {error && (
          <Card>
            <div className="flex items-center gap-2">
              <Icon name="warning" size={16} className="text-danger" />
              <p className="text-xs text-danger">{error}</p>
            </div>
          </Card>
        )}

        {/* Insufficient balance */}
        {!hasEnoughCoins && (
          <Card>
            <div className="flex items-center gap-2">
              <Icon name="warning" size={16} className="text-warning" />
              <p className="text-xs text-warning">
                You need at least {COST} coins.{" "}
                <b className="text-content-primary">
                  {COST - (user?.coin_balance ?? 0)} more
                </b>{" "}
                required.
              </p>
            </div>
          </Card>
        )}

        <Button fullWidth disabled={!canAnalyze} onClick={analyze}>
          {!hasEnoughCoins ? (
            `Need ${COST - (user?.coin_balance ?? 0)} more coins`
          ) : wordCount < 50 ? (
            `Need ${50 - wordCount} more words`
          ) : (
            <>
              <Icon name="sparkles" size={16} />
              Analyze Essay ({COST} coins)
            </>
          )}
        </Button>

        <p className="text-center text-xs text-content-faint">
          Powered by Gemini · Structured feedback · 100% private
        </p>
      </div>
    );
  }

  // ============================================================
  // ANALYZING
  // ============================================================
  if (stage === "analyzing") {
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
              AI is analyzing your essay...
            </p>
            <p className="max-w-xs text-sm text-content-muted">
              Checking hook, show-don't-tell, clichés, and reflection. Usually
              takes 10-30 seconds.
            </p>
          </div>
        </Card>

        <Card>
          <div className="space-y-3">
            <div className="h-3 w-1/3 animate-pulse rounded-full bg-border" />
            <div className="h-2 animate-pulse rounded-full bg-border" />
            <div className="h-2 w-5/6 animate-pulse rounded-full bg-border" />
            <div className="h-2 w-4/6 animate-pulse rounded-full bg-border" />
          </div>
        </Card>
      </div>
    );
  }

  // ============================================================
  // RESULT
  // ============================================================
  if (stage === "result" && result) {
    const needsMentor = result.overall_score < 80;

    return (
      <div className="space-y-4">
        {/* Overall score */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ type: "spring", stiffness: 200, damping: 20 }}
        >
          <Card variant={result.overall_score >= 80 ? "glow" : "default"}>
            <div className="flex flex-col items-center gap-3 py-4">
              <ScoreRing score={result.overall_score} />
              <p
                className={`text-base font-bold ${scoreColor(result.overall_score)}`}
              >
                {scoreLabel(result.overall_score)}
              </p>
              <p className="text-xs text-content-muted">
                Overall Essay Score
              </p>
            </div>
          </Card>
        </motion.div>

        {/* Breakdown */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="match" size={16} className="text-accent" />
            <h2 className="text-sm font-semibold text-content-primary">
              Breakdown
            </h2>
          </div>
          <div className="mt-3 space-y-3">
            <ScoreBar
              label="Hook"
              score={result.hook_score}
              weight={25}
              icon="sparkles"
            />
            <ScoreBar
              label="Show, Don't Tell"
              score={result.show_dont_tell_score}
              weight={25}
              icon="user"
            />
            <ScoreBar
              label="Cliché-free"
              score={result.cliche_score}
              weight={25}
              icon="close"
            />
            <ScoreBar
              label="Reflection"
              score={result.reflection_score}
              weight={25}
              icon="ai"
            />
          </div>
        </Card>

        {/* Strengths */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="success" size={16} className="text-success" />
            <h2 className="text-sm font-semibold text-success">Strengths</h2>
          </div>
          <ul className="mt-3 space-y-2">
            {result.strengths.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-content-muted">
                <Icon
                  name="check"
                  size={16}
                  strokeWidth={2.5}
                  className="mt-0.5 shrink-0 text-success"
                />
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </Card>

        {/* Critical flaws */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="warning" size={16} className="text-danger" />
            <h2 className="text-sm font-semibold text-danger">
              Critical Flaws
            </h2>
          </div>
          <ul className="mt-3 space-y-2">
            {result.critical_flaws.map((f, i) => (
              <li key={i} className="flex gap-2 text-sm text-content-muted">
                <Icon
                  name="close"
                  size={14}
                  strokeWidth={2.5}
                  className="mt-0.5 shrink-0 text-danger"
                />
                <span>{f}</span>
              </li>
            ))}
          </ul>
        </Card>

        {/* Actionable tips */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="sparkles" size={16} className="text-gold" />
            <h2 className="text-sm font-semibold text-gold">
              3 Golden Tips
            </h2>
          </div>
          <ol className="mt-3 space-y-3">
            {result.actionable_tips.map((t, i) => (
              <li key={i} className="flex gap-3 text-sm">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gold-soft text-xs font-bold text-gold">
                  {i + 1}
                </span>
                <span className="text-content-muted">{t}</span>
              </li>
            ))}
          </ol>
        </Card>

        {/* B2B Funnel */}
        {needsMentor && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <Card variant="glow">
              <div className="flex items-start gap-3">
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Icon name="target" size={24} strokeWidth={1.75} />
                </div>
                <div className="flex-1">
                  <h2 className="text-sm font-semibold text-content-primary">
                    Want to reach Ivy League level?
                  </h2>
                  <p className="mt-1 text-xs text-content-muted">
                    Get a 1-on-1 consultation with a top mentor who has
                    successfully guided students to MIT, Harvard, and Oxford.
                  </p>
                  <div className="mt-3">
                    <Button size="sm" fullWidth>
                      <Icon name="phone" size={14} />
                      Book Free Consultation
                    </Button>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>
        )}

        {/* Actions */}
        <div className="flex gap-2">
          <Button variant="secondary" fullWidth onClick={reset}>
            <Icon name="arrow-left" size={16} />
            New Essay
          </Button>
          <Button
            fullWidth
            onClick={() =>
              showToast({
                type: "info",
                title: "Coming soon",
                message: "Share results feature is in development.",
              })
            }
          >
            <Icon name="share" size={16} />
            Share
          </Button>
        </div>

        <p className="pb-2 text-center text-xs text-content-faint">
          Analysis ID: {result.id.slice(0, 8)} · Powered by Gemini
        </p>
      </div>
    );
  }

  return null;
}
