import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { useUserStore } from "@/store/userStore";
import { FEATURE_COSTS, spentSuffix } from "@/lib/constants";
import { useToastStore } from "@/store/toastStore";
import { matchService } from "@/services/match";
import type { MatchAssessmentResponse } from "@/types";

const COST = FEATURE_COSTS.MATCH_RATE;

interface Project {
  id: string;
  title: string;
  description: string;
}

interface Activity {
  id: string;
  title: string;
  impact: string;
}

type Stage = "input" | "analyzing" | "result";

const SUGGESTED_UNIVERSITIES = [
  "MIT",
  "Harvard University",
  "Stanford University",
  "Oxford University",
];

function categoryMeta(category: string): {
  color: string;
  bg: string;
  label: string;
  icon: IconName;
} {
  if (category === "Likely") {
    return {
      color: "text-success",
      bg: "bg-success-soft",
      label: "Likely",
      icon: "check",
    };
  }
  if (category === "Match") {
    return {
      color: "text-accent",
      bg: "bg-accent-soft",
      label: "Match",
      icon: "target",
    };
  }
  if (category === "Reach") {
    return {
      color: "text-gold",
      bg: "bg-gold-soft",
      label: "Reach",
      icon: "flame",
    };
  }
  return {
    color: "text-danger",
    bg: "bg-danger-soft",
    label: "High Reach",
    icon: "warning",
  };
}

export default function MatchRate() {
  const user = useUserStore((s) => s.user);
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  // Target university
  const [university, setUniversity] = useState("");

  // Academic
  const [sat, setSat] = useState("");
  const [ielts, setIelts] = useState("");
  const [toefl, setToefl] = useState("");
  const [gpa, setGpa] = useState("");
  const [major, setMajor] = useState("");

  // Projects
  const [projects, setProjects] = useState<Project[]>([]);
  const [newProject, setNewProject] = useState({ title: "", description: "" });
  const [showProjectForm, setShowProjectForm] = useState(false);

  // Activities
  const [activities, setActivities] = useState<Activity[]>([]);
  const [newActivity, setNewActivity] = useState({ title: "", impact: "" });
  const [showActivityForm, setShowActivityForm] = useState(false);

  // Result
  const [stage, setStage] = useState<Stage>("input");
  const [result, setResult] = useState<MatchAssessmentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const hasEnoughCoins = (user?.coin_balance ?? 0) >= COST;
  const canAnalyze =
    university.trim().length >= 2 &&
    sat.trim() !== "" &&
    gpa.trim() !== "" &&
    hasEnoughCoins;

  const addProject = () => {
    if (!newProject.title.trim()) return;
    setProjects([
      ...projects,
      {
        id: crypto.randomUUID(),
        title: newProject.title.trim(),
        description: newProject.description.trim(),
      },
    ]);
    setNewProject({ title: "", description: "" });
    setShowProjectForm(false);
  };

  const addActivity = () => {
    if (!newActivity.title.trim()) return;
    setActivities([
      ...activities,
      {
        id: crypto.randomUUID(),
        title: newActivity.title.trim(),
        impact: newActivity.impact.trim(),
      },
    ]);
    setNewActivity({ title: "", impact: "" });
    setShowActivityForm(false);
  };

  const analyze = async () => {
    if (!canAnalyze) return;
    setError(null);
    setStage("analyzing");

    // Build extracurriculars list from projects + activities
    const ecList: string[] = [
      ...projects.map((p) =>
        p.description ? `${p.title} — ${p.description}` : p.title,
      ),
      ...activities.map((a) =>
        a.impact ? `${a.title} — ${a.impact}` : a.title,
      ),
    ];

    try {
      const res = await matchService.assess({
        target_university: university.trim(),
        sat_total: sat ? parseInt(sat) : null,
        ielts: ielts ? parseFloat(ielts) : null,
        toefl: toefl ? parseInt(toefl) : null,
        gpa: parseFloat(gpa),
        extracurriculars: ecList,
        intended_major: major.trim() || null,
      });
      setResult(res);
      updateBalance(-res.coins_spent);
      setStage("result");
      showToast({
        type: "success",
        title: "Assessment ready!",
        message: `${res.category} · ${res.overall_score}/100${spentSuffix(res.coins_spent)}`,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setStage("input");
      showToast({
        type: "error",
        title: "Assessment failed",
        message: msg,
      });
    }
  };

  const reset = () => {
    setStage("input");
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
          <div className="flex items-center gap-2">
            <Icon name="match" size={18} className="text-accent" />
            <h1 className="text-base font-semibold text-content-primary">
              Profile Assessment
            </h1>
          </div>
          <p className="mt-1 text-xs text-content-muted">
            Get a <b>Profile Strength Score</b> and honest AI feedback for your
            target university. No fake probabilities.
          </p>
        </Card>

        {/* Balance */}
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Balance
              </p>
              <p
                className={`mt-1 text-lg font-bold ${
                  hasEnoughCoins ? "text-gold" : "text-danger"
                }`}
              >
                {user?.coin_balance ?? 0}
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Cost
              </p>
              <p className="mt-1 text-lg font-bold text-content-primary">
                {COST}
              </p>
            </div>
          </div>
        </Card>

        {/* Target University */}
        <Card>
          <h2 className="text-sm font-semibold text-content-primary">
            🎯 Target University
          </h2>
          <input
            type="text"
            value={university}
            onChange={(e) => setUniversity(e.target.value)}
            placeholder="e.g. MIT, Harvard, Stanford..."
            className="input-base mt-2"
          />
          <div className="mt-2 flex flex-wrap gap-2">
            {SUGGESTED_UNIVERSITIES.map((u) => (
              <button
                key={u}
                type="button"
                onClick={() => setUniversity(u)}
                className="rounded-full border border-border bg-surface-subtle px-3 py-1 text-xs text-content-muted hover:border-accent/40"
              >
                {u}
              </button>
            ))}
          </div>
        </Card>

        {/* Academic */}
        <Card>
          <h2 className="text-sm font-semibold text-content-primary">
            📊 Academic Profile
          </h2>
          <div className="mt-3 space-y-3">
            <input
              type="number"
              value={sat}
              onChange={(e) => setSat(e.target.value)}
              placeholder="SAT total (400-1600) *"
              className="input-base"
            />
            <input
              type="number"
              value={ielts}
              onChange={(e) => setIelts(e.target.value)}
              placeholder="IELTS (0-9)"
              step="0.5"
              className="input-base"
            />
            <input
              type="number"
              value={toefl}
              onChange={(e) => setToefl(e.target.value)}
              placeholder="TOEFL (0-120)"
              className="input-base"
            />
            <input
              type="number"
              value={gpa}
              onChange={(e) => setGpa(e.target.value)}
              placeholder="GPA (0-4.0) *"
              step="0.01"
              className="input-base"
            />
            <input
              type="text"
              value={major}
              onChange={(e) => setMajor(e.target.value)}
              placeholder="Intended major (e.g. Computer Science)"
              className="input-base"
            />
          </div>
        </Card>

        {/* Projects */}
        <Card>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Icon name="portfolio" size={16} className="text-accent" />
              <h2 className="text-sm font-semibold text-content-primary">
                Projects
              </h2>
            </div>
            {!showProjectForm && (
              <button
                type="button"
                onClick={() => setShowProjectForm(true)}
                className="flex items-center gap-1 text-xs text-accent hover:underline"
              >
                <Icon name="plus" size={12} strokeWidth={2.5} />
                Add
              </button>
            )}
          </div>

          <AnimatePresence>
            {showProjectForm && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-3 space-y-2 overflow-hidden"
              >
                <input
                  type="text"
                  value={newProject.title}
                  onChange={(e) =>
                    setNewProject({ ...newProject, title: e.target.value })
                  }
                  placeholder="Project title"
                  className="input-base"
                />
                <textarea
                  value={newProject.description}
                  onChange={(e) =>
                    setNewProject({
                      ...newProject,
                      description: e.target.value,
                    })
                  }
                  rows={2}
                  placeholder="Description & impact"
                  className="input-base resize-none"
                />
                <div className="flex gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    fullWidth
                    onClick={() => {
                      setShowProjectForm(false);
                      setNewProject({ title: "", description: "" });
                    }}
                  >
                    Cancel
                  </Button>
                  <Button
                    size="sm"
                    fullWidth
                    onClick={addProject}
                    disabled={!newProject.title.trim()}
                  >
                    Add
                  </Button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {projects.length > 0 && (
            <div className="mt-3 space-y-2">
              {projects.map((p) => (
                <div
                  key={p.id}
                  className="flex items-start gap-2 rounded-xl border border-border bg-surface-subtle p-3"
                >
                  <Icon
                    name="portfolio"
                    size={16}
                    className="mt-0.5 shrink-0 text-accent"
                  />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-content-primary">
                      {p.title}
                    </p>
                    {p.description && (
                      <p className="mt-0.5 text-xs text-content-muted">
                        {p.description}
                      </p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setProjects(projects.filter((x) => x.id !== p.id))
                    }
                    className="text-content-faint hover:text-danger"
                    aria-label="Remove"
                  >
                    <Icon name="close" size={14} strokeWidth={2.5} />
                  </button>
                </div>
              ))}
            </div>
          )}

          {projects.length === 0 && !showProjectForm && (
            <p className="mt-3 text-xs text-content-muted">No projects yet.</p>
          )}
        </Card>

        {/* Activities */}
        <Card>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Icon name="activity" size={16} className="text-gold" />
              <h2 className="text-sm font-semibold text-content-primary">
                Extracurricular Activities
              </h2>
            </div>
            {!showActivityForm && (
              <button
                type="button"
                onClick={() => setShowActivityForm(true)}
                className="flex items-center gap-1 text-xs text-accent hover:underline"
              >
                <Icon name="plus" size={12} strokeWidth={2.5} />
                Add
              </button>
            )}
          </div>

          <AnimatePresence>
            {showActivityForm && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-3 space-y-2 overflow-hidden"
              >
                <input
                  type="text"
                  value={newActivity.title}
                  onChange={(e) =>
                    setNewActivity({ ...newActivity, title: e.target.value })
                  }
                  placeholder="Activity title"
                  className="input-base"
                />
                <input
                  type="text"
                  value={newActivity.impact}
                  onChange={(e) =>
                    setNewActivity({ ...newActivity, impact: e.target.value })
                  }
                  placeholder="Impact (e.g., 300+ students)"
                  className="input-base"
                />
                <div className="flex gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    fullWidth
                    onClick={() => {
                      setShowActivityForm(false);
                      setNewActivity({ title: "", impact: "" });
                    }}
                  >
                    Cancel
                  </Button>
                  <Button
                    size="sm"
                    fullWidth
                    onClick={addActivity}
                    disabled={!newActivity.title.trim()}
                  >
                    Add
                  </Button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {activities.length > 0 && (
            <div className="mt-3 space-y-2">
              {activities.map((a) => (
                <div
                  key={a.id}
                  className="flex items-start gap-2 rounded-xl border border-border bg-surface-subtle p-3"
                >
                  <Icon
                    name="activity"
                    size={16}
                    className="mt-0.5 shrink-0 text-gold"
                  />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-content-primary">
                      {a.title}
                    </p>
                    {a.impact && (
                      <p className="mt-0.5 text-xs text-accent">{a.impact}</p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setActivities(activities.filter((x) => x.id !== a.id))
                    }
                    className="text-content-faint hover:text-danger"
                    aria-label="Remove"
                  >
                    <Icon name="close" size={14} strokeWidth={2.5} />
                  </button>
                </div>
              ))}
            </div>
          )}

          {activities.length === 0 && !showActivityForm && (
            <p className="mt-3 text-xs text-content-muted">
              No activities yet.
            </p>
          )}
        </Card>

        {error && (
          <Card>
            <div className="flex items-center gap-2">
              <Icon name="warning" size={16} className="text-danger" />
              <p className="text-xs text-danger">{error}</p>
            </div>
          </Card>
        )}

        {!hasEnoughCoins && (
          <Card>
            <div className="flex items-center gap-2">
              <Icon name="warning" size={16} className="text-warning" />
              <p className="text-xs text-warning">
                You need at least {COST} coins. Have {user?.coin_balance ?? 0}.
              </p>
            </div>
          </Card>
        )}

        <Button fullWidth disabled={!canAnalyze} onClick={analyze}>
          <Icon name="target" size={16} />
          {!hasEnoughCoins
            ? `Need ${COST - (user?.coin_balance ?? 0)} more coins`
            : `Calculate Profile Strength (${COST} coins)`}
        </Button>

        {!canAnalyze && hasEnoughCoins && (
          <p className="text-center text-xs text-content-faint">
            * University, SAT, and GPA are required
          </p>
        )}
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
              Analyzing your profile...
            </p>
            <p className="max-w-xs text-sm text-content-muted">
              Comparing your stats with admitted students at{" "}
              {university || "your target"}. Takes 15-30 seconds.
            </p>
          </div>
        </Card>
      </div>
    );
  }

  // ============================================================
  // RESULT
  // ============================================================
  if (stage === "result" && result) {
    const meta = categoryMeta(result.category);

    return (
      <div className="space-y-4">
        {/* Profile Strength */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ type: "spring", stiffness: 200, damping: 20 }}
        >
          <Card variant={result.overall_score >= 70 ? "glow" : "default"}>
            <div className="flex flex-col items-center gap-3 py-4">
              <ScoreRing score={result.overall_score} />
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Profile Strength
              </p>
              <div
                className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wider ${meta.bg} ${meta.color}`}
              >
                <Icon name={meta.icon} size={12} strokeWidth={2.5} />
                {meta.label}
              </div>
              <p className="text-xs text-content-muted">
                for {result.target_university}
              </p>
            </div>
          </Card>
        </motion.div>

        {/* Breakdown */}
        <Card>
          <h2 className="text-sm font-semibold text-content-primary">
            Profile Breakdown
          </h2>
          <div className="mt-3 space-y-3">
            <ScoreBar
              label="Academic"
              score={result.dimensions.academic}
              weight={30}
              icon="essay"
            />
            <ScoreBar
              label="Tests"
              score={result.dimensions.tests}
              weight={25}
              icon="match"
            />
            <ScoreBar
              label="Extracurriculars"
              score={result.dimensions.extracurriculars}
              weight={25}
              icon="activity"
            />
            <ScoreBar
              label="Awards"
              score={result.dimensions.awards}
              weight={10}
              icon="scholarship"
            />
            <ScoreBar
              label="Research"
              score={result.dimensions.research}
              weight={5}
              icon="ai"
            />
            <ScoreBar
              label="Fit"
              score={result.dimensions.fit}
              weight={5}
              icon="target"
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

        {/* Gaps */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="warning" size={16} className="text-danger" />
            <h2 className="text-sm font-semibold text-danger">Gaps</h2>
          </div>
          <ul className="mt-3 space-y-2">
            {result.gaps.map((g, i) => (
              <li key={i} className="flex gap-2 text-sm text-content-muted">
                <Icon
                  name="close"
                  size={14}
                  strokeWidth={2.5}
                  className="mt-0.5 shrink-0 text-danger"
                />
                <span>{g}</span>
              </li>
            ))}
          </ul>
        </Card>

        {/* Action Tips */}
        <Card>
          <div className="flex items-center gap-2">
            <Icon name="sparkles" size={16} className="text-gold" />
            <h2 className="text-sm font-semibold text-gold">
              3 Action Tips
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

        {/* Disclaimer */}
        <Card>
          <div className="flex items-start gap-2">
            <Icon
              name="info"
              size={16}
              className="mt-0.5 shrink-0 text-accent"
            />
            <p className="text-xs text-content-muted">
              <b className="text-content-primary">Note:</b> {result.disclaimer}
            </p>
          </div>
        </Card>

        {/* Actions */}
        <div className="flex gap-2">
          <Button variant="secondary" fullWidth onClick={reset}>
            <Icon name="arrow-left" size={16} />
            Edit Profile
          </Button>
          <Button
            fullWidth
            onClick={() =>
              showToast({
                type: "info",
                title: "Coming soon",
                message: "Share results is in development.",
              })
            }
          >
            <Icon name="share" size={16} />
            Share
          </Button>
        </div>
      </div>
    );
  }

  return null;
}
