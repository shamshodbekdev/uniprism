import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { FEATURE_COSTS, costLabel, spentSuffix } from "@/lib/constants";
import { useToastStore } from "@/store/toastStore";
import { facultyService } from "@/services/faculty";
import type { FacultyMatch, FacultySearchResponse } from "@/types";

const COST = FEATURE_COSTS.FACULTY_CONNECT;
type Stage = "input" | "loading" | "results";

const SUGGESTED_TOPICS = [
  "Quantum Computing",
  "Artificial Intelligence",
  "Cancer Biology",
  "Climate Science",
];

const SEARCH_STEPS: { after: number; text: string }[] = [
  { after: 0, text: "Finding researchers working on your topic…" },
  { after: 5, text: "Reading their latest papers…" },
  { after: 12, text: "Drafting your personalized emails…" },
];

/** Live feedback while the search runs (it can take up to ~1 minute). */
function SearchProgress() {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const started = Date.now();
    const id = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => window.clearInterval(id);
  }, []);

  const step = [...SEARCH_STEPS].reverse().find((s) => elapsed >= s.after) ?? SEARCH_STEPS[0];

  return (
    <>
      <p className="text-base font-semibold text-content-primary">Searching… {elapsed}s</p>
      <p className="max-w-xs text-sm text-content-muted">{step.text}</p>
      <p className="max-w-xs text-xs text-content-faint">
        {elapsed < 40
          ? "This may take up to 1 minute — please keep the app open."
          : "Almost there — finishing the last emails. Thanks for your patience!"}
      </p>
    </>
  );
}

export default function FacultyConnect() {
  const user = useUserStore((s) => s.user);
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  const [stage, setStage] = useState<Stage>("input");
  const [topic, setTopic] = useState("");
  const [skills, setSkills] = useState("");
  const [studentName, setStudentName] = useState(user?.full_name ?? "");
  const [response, setResponse] = useState<FacultySearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const hasEnoughCoins = (user?.coin_balance ?? 0) >= COST;
  const canSearch =
    topic.trim().length >= 3 &&
    skills.trim().length >= 10 &&
    studentName.trim().length >= 1 &&
    hasEnoughCoins;

  const search = async () => {
    if (!canSearch) return;
    setError(null);
    setStage("loading");

    try {
      const result = await facultyService.search({
        topic: topic.trim(),
        student_skills: skills.trim(),
        student_name: studentName.trim(),
        max_results: 3,
      });
      setResponse(result);
      updateBalance(-result.coins_spent);
      setStage("results");
      showToast({
        type: "success",
        title: "Matches ready!",
        message: `${result.matches.length} professors found${spentSuffix(result.coins_spent)}`,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setStage("input");
      showToast({
        type: "error",
        title: "Search failed",
        message: msg,
      });
    }
  };

  const reset = () => {
    setStage("input");
    setResponse(null);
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
              <Icon name="ai" size={24} strokeWidth={1.75} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-content-primary">
                Faculty Connect
              </h1>
              <p className="mt-0.5 text-xs text-content-muted">
                Find real professors and get a personalized cold email.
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
              {COST > 0 ? (
                <div className="mt-1 flex items-center justify-end gap-1.5">
                  <p className="text-lg font-bold text-content-primary">
                    {COST}
                  </p>
                  <Icon name="coin" size={16} className="text-gold" />
                </div>
              ) : (
                <p className="mt-1 text-lg font-bold text-success">Free</p>
              )}
            </div>
          </div>
        </Card>

        {/* Topic */}
        <Card>
          <label className="text-sm font-medium text-content-primary">
            Research topic
          </label>
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g. Quantum Computing, Cancer Biology..."
            className="input-base mt-2 w-full"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            {SUGGESTED_TOPICS.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTopic(t)}
                className="rounded-full border border-border bg-surface-subtle px-3 py-1 text-xs text-content-muted transition-colors hover:border-accent/40 hover:text-content-primary"
              >
                {t}
              </button>
            ))}
          </div>
        </Card>

        {/* Skills */}
        <Card>
          <label className="text-sm font-medium text-content-primary">
            Your skills & interests
          </label>
          <textarea
            value={skills}
            onChange={(e) => setSkills(e.target.value)}
            rows={4}
            placeholder="e.g. Python, NumPy, machine learning, basic quantum mechanics"
            className="mt-2 w-full resize-none rounded-xl border border-border bg-surface-subtle p-3 text-sm text-content-primary placeholder:text-content-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <p className="mt-1 text-xs text-content-faint">
            Used by AI to personalize your email · Minimum 10 characters
          </p>
        </Card>

        {/* Name */}
        <Card>
          <label className="text-sm font-medium text-content-primary">
            Your full name
          </label>
          <input
            type="text"
            value={studentName}
            onChange={(e) => setStudentName(e.target.value)}
            placeholder="Shamshodbek Developer"
            className="input-base mt-2 w-full"
          />
          <p className="mt-1 text-xs text-content-faint">
            Will appear in the email signature
          </p>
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

        <Button fullWidth disabled={!canSearch} onClick={search}>
          {!hasEnoughCoins ? (
            `Need ${COST - (user?.coin_balance ?? 0)} more coins`
          ) : topic.trim().length < 3 ? (
            "Enter a topic"
          ) : skills.trim().length < 10 ? (
            "Describe your skills (min 10 chars)"
          ) : (
            <>
              <Icon name="sparkles" size={16} />
              Find Professors{COST > 0 ? ` (${costLabel(COST)})` : " · Free"}
            </>
          )}
        </Button>

        <p className="text-center text-xs text-content-faint">
          Powered by OpenAlex + Gemini · Real professors · 100% personalized
        </p>
      </div>
    );
  }

  // ============================================================
  // LOADING
  // ============================================================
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
            <SearchProgress />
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
  // RESULTS
  // ============================================================
  if (stage === "results" && response) {
    return (
      <div className="space-y-4">
        <Card variant="glow">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-success/20 text-success">
              <Icon name="success" size={20} strokeWidth={2} />
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-content-primary">
                {response.matches.length} professors found
              </p>
              <p className="text-xs text-content-muted">
                Topic: {response.topic} · Spent {response.coins_spent} coins
              </p>
            </div>
          </div>
        </Card>

        <AnimatePresence>
          {response.matches.map((match, idx) => (
            <motion.div
              key={match.professor.openalex_id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.1 }}
            >
              <MatchCard match={match} />
            </motion.div>
          ))}
        </AnimatePresence>

        <div className="flex gap-2 pb-2">
          <Button variant="secondary" fullWidth onClick={reset}>
            <Icon name="arrow-left" size={16} />
            New Search
          </Button>
        </div>
      </div>
    );
  }

  return null;
}

// ============================================================
// Match Card Component
// ============================================================
function MatchCard({ match }: { match: FacultyMatch }) {
  const [showEmail, setShowEmail] = useState(false);
  const showToast = useToastStore((s) => s.show);

  const copyEmail = async () => {
    const text = `Subject: ${match.email.subject}\n\n${match.email.body}`;
    try {
      await navigator.clipboard.writeText(text);
      showToast({
        type: "success",
        title: "Email copied!",
        message: "Paste it into your email client.",
      });
    } catch {
      showToast({
        type: "error",
        title: "Copy failed",
        message: "Please copy manually.",
      });
    }
  };

  const scoreColor =
    match.match_score >= 85
      ? "text-success"
      : match.match_score >= 70
        ? "text-gold"
        : "text-content-muted";

  return (
    <Card>
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <Icon name="user" size={16} className="text-accent" />
            <h3 className="truncate text-sm font-semibold text-content-primary">
              {match.professor.name}
            </h3>
          </div>
          <p className="mt-0.5 truncate text-xs text-content-muted">
            {match.professor.institution}
          </p>
        </div>
        <div className="text-right">
          <p className={`text-lg font-bold ${scoreColor}`}>
            {match.match_score}
          </p>
          <p className="text-[10px] uppercase tracking-wider text-content-faint">
            Match
          </p>
        </div>
      </div>

      {/* Stats */}
      <div className="mt-3 flex gap-3 text-xs">
        <span className="flex items-center gap-1 text-content-muted">
          <Icon name="sparkles" size={12} className="text-gold" />
          {match.professor.cited_by_count.toLocaleString()} citations
        </span>
        <span className="flex items-center gap-1 text-content-muted">
          <Icon name="essay" size={12} className="text-accent" />
          {match.professor.works_count} papers
        </span>
      </div>

      {/* Paper */}
      <div className="mt-3 rounded-xl border border-border bg-surface-subtle p-3">
        <p className="text-xs font-semibold text-content-primary">
          📄 {match.paper.title}
        </p>
        {match.paper.year && (
          <p className="mt-0.5 text-[10px] text-content-faint">
            {match.paper.year}
          </p>
        )}
        <div className="mt-2 space-y-2 text-xs">
          <div>
            <span className="font-semibold text-success">
              💡 Key finding:
            </span>
            <p className="mt-0.5 text-content-muted">
              {match.paper.key_finding}
            </p>
          </div>
          <div>
            <span className="font-semibold text-warning">
              ⚠️ Challenge:
            </span>
            <p className="mt-0.5 text-content-muted">
              {match.paper.current_challenge}
            </p>
          </div>
          <div>
            <span className="font-semibold text-accent">
              🎯 Your role:
            </span>
            <p className="mt-0.5 text-content-muted">
              {match.paper.student_role}
            </p>
          </div>
        </div>
      </div>

      {/* Email toggle */}
      <button
        type="button"
        onClick={() => setShowEmail((s) => !s)}
        className="mt-3 flex w-full items-center justify-between rounded-xl border border-border bg-surface-subtle px-3 py-2 text-xs font-semibold text-content-primary transition-colors hover:border-accent/40"
      >
        <span className="flex items-center gap-2">
          <Icon name="send" size={14} className="text-accent" />
          {showEmail ? "Hide email" : "Show email draft"}
          <span className="text-content-faint">
            ({match.email.word_count} words)
          </span>
        </span>
        <Icon
          name="arrow-right"
          size={14}
          className={`transition-transform ${showEmail ? "rotate-90" : ""}`}
        />
      </button>

      {/* Email content */}
      <AnimatePresence>
        {showEmail && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="mt-2 rounded-xl border border-border bg-surface-subtle p-3">
              <p className="text-xs font-semibold text-content-primary">
                Subject: {match.email.subject}
              </p>
              <p className="mt-2 whitespace-pre-line text-xs text-content-muted">
                {match.email.body}
              </p>
              <div className="mt-3">
                <Button size="sm" fullWidth onClick={copyEmail}>
                  <Icon name="share" size={14} />
                  Copy Email
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}
