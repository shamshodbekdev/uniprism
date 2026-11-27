import { useEffect, useState } from "react";
import { Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { Avatar } from "@/components/unispeak/Avatar";
import { EvaluationReport } from "@/components/unispeak/EvaluationReport";
import { LiveRoom } from "@/components/unispeak/LiveRoom";
import { RoleplayWarning } from "@/components/unispeak/RoleplayWarning";
import { TranscriptView } from "@/components/unispeak/TranscriptView";
import { useUniSpeakSession } from "@/hooks/useUniSpeakSession";
import { ROUTES } from "@/lib/constants";
import { sectionById, type Gender, type Section, type Variant } from "@/lib/unispeak";

const PREFS_KEY = "unispeak:prefs";

interface Prefs {
  variants?: Record<string, string>;
  voice?: Gender;
  uzbek?: boolean;
  university?: string;
  major?: string;
}

function loadPrefs(): Prefs {
  try {
    return JSON.parse(localStorage.getItem(PREFS_KEY) ?? "{}") as Prefs;
  } catch {
    return {};
  }
}

function savePrefs(prefs: Prefs): void {
  try {
    localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
  } catch {
    /* private mode */
  }
}

const SCORING_STEPS: Record<Section["id"], string[]> = {
  ielts: ["Listening to your answers", "Checking fluency & coherence", "Rating vocabulary and grammar", "Calculating your band"],
  cefr: ["Listening to your answers", "Checking range and accuracy", "Rating your arguments", "Finding your CEFR level"],
  daily: ["Listening to your conversation", "Checking grammar and vocabulary", "Rating your conversation skills", "Writing your feedback"],
  visa: ["Reviewing your answers", "Checking purpose and finances", "Looking for red flags", "Estimating your approval chance"],
  admissions: ["Reviewing your answers", "Checking structure and examples", "Rating authenticity and impact", "Writing your feedback"],
};

// ---------- setup pieces ----------

function VariantPicker({
  section,
  value,
  onChange,
  gender,
}: {
  section: Section;
  value: string;
  onChange: (key: string) => void;
  gender: Gender;
}) {
  if (section.variants.length === 1) return null;
  if (section.id === "daily") {
    return (
      <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label={section.variantLabel}>
        {section.variants.map((v) => {
          const selected = v.key === value;
          return (
            <button
              key={v.key}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => onChange(v.key)}
              className={`relative flex flex-col items-center rounded-2xl border p-3 text-center transition-colors ${
                v.vip ? "col-span-2" : ""
              } ${selected ? "border-accent bg-accent-soft" : "border-border bg-surface-elevated hover:border-accent/40"}`}
            >
              {v.vip && (
                <span className="absolute right-2 top-2 inline-flex items-center gap-1 rounded-full bg-gradient-to-r from-violet-600 to-fuchsia-600 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
                  <Icon name="crown" size={11} /> VIP
                </span>
              )}
              <Avatar emotion={v.emotion ?? "neutral"} gender={gender} glasses={v.vip} size={64} />
              <span className="mt-1 text-sm font-semibold text-content-primary">{v.title}</span>
              <span className="text-[11px] leading-tight text-content-muted">{v.subtitle}</span>
            </button>
          );
        })}
      </div>
    );
  }
  return (
    <div className="space-y-2" role="radiogroup" aria-label={section.variantLabel}>
      {section.variants.map((v) => {
        const selected = v.key === value;
        return (
          <button
            key={v.key}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(v.key)}
            className={`flex w-full items-center gap-3 rounded-2xl border p-3 text-left transition-colors ${
              selected ? "border-accent bg-accent-soft" : "border-border bg-surface-elevated hover:border-accent/40"
            }`}
          >
            {v.flag ? (
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-surface-subtle text-xl" aria-hidden>
                {v.flag}
              </span>
            ) : (
              <span
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  selected ? "bg-accent text-white" : "bg-surface-subtle text-content-muted"
                }`}
              >
                {v.minutes}′
              </span>
            )}
            <span className="min-w-0 flex-1">
              <span className="block text-sm font-semibold text-content-primary">{v.title}</span>
              <span className="block text-xs text-content-muted">
                {v.subtitle}
                {v.flag ? ` · up to ${v.minutes} min` : ""}
              </span>
            </span>
            {selected && <Icon name="check" size={18} className="shrink-0 text-accent" />}
          </button>
        );
      })}
    </div>
  );
}

function VoicePicker({ value, onChange }: { value: Gender; onChange: (g: Gender) => void }) {
  return (
    <div className="grid grid-cols-2 gap-1 rounded-2xl border border-border bg-surface-subtle p-1" role="radiogroup" aria-label="AI voice">
      {(["female", "male"] as const).map((g) => {
        const selected = g === value;
        return (
          <button
            key={g}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(g)}
            className={`relative flex items-center justify-center gap-1.5 rounded-xl py-2 text-sm font-semibold transition-colors ${
              selected ? "text-accent" : "text-content-muted hover:text-content-primary"
            }`}
          >
            {selected && (
              <motion.span layoutId="voice-pill" className="absolute inset-0 rounded-xl bg-surface-elevated shadow-sm" transition={{ type: "spring", stiffness: 400, damping: 32 }} />
            )}
            <Icon name="headphones" size={15} className="relative" />
            <span className="relative">{g === "female" ? "Female voice" : "Male voice"}</span>
          </button>
        );
      })}
    </div>
  );
}

function UzbekToggle({ value, onChange }: { value: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={value}
      onClick={() => onChange(!value)}
      className="flex w-full items-center gap-3 rounded-2xl border border-border bg-surface-elevated p-3 text-left transition-colors hover:border-accent/40"
    >
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-surface-subtle text-xl" aria-hidden>
        🇺🇿
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-semibold text-content-primary">Help in Uzbek</span>
        <span className="block text-xs leading-snug text-content-muted">
          O‘zbekcha yordam: the AI explains in Uzbek when you’re stuck. Great for beginners (A1–A2).
        </span>
      </span>
      <span
        className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${value ? "bg-accent" : "bg-border"}`}
        aria-hidden
      >
        <motion.span
          className="absolute top-0.5 h-5 w-5 rounded-full bg-white shadow"
          animate={{ left: value ? 22 : 2 }}
          transition={{ type: "spring", stiffness: 500, damping: 32 }}
        />
      </span>
    </button>
  );
}

// ---------- page ----------

export default function UniSpeakSection() {
  const { section: sectionId } = useParams();
  const section = sectionById(sectionId);
  if (!section) return <Navigate to={ROUTES.UNISPEAK} replace />;
  return <SectionFlow key={section.id} section={section} />;
}

function SectionFlow({ section }: { section: Section }) {
  const navigate = useNavigate();
  const live = useUniSpeakSession();
  const [prefs] = useState(loadPrefs);
  // ?v=<scenario> preselects a variant (e.g. the VIP page's "Start a mentor session").
  const [params] = useSearchParams();
  const [variantKey, setVariantKey] = useState(() => {
    const wanted = params.get("v");
    if (wanted && section.variants.some((v) => v.key === wanted)) return wanted;
    return prefs.variants?.[section.id] ?? section.variants[0].key;
  });
  const [voice, setVoice] = useState<Gender>(prefs.voice ?? "female");
  const [uzbek, setUzbek] = useState(prefs.uzbek ?? true);
  const [university, setUniversity] = useState(prefs.university ?? "");
  const [major, setMajor] = useState(prefs.major ?? "");
  const [step, setStep] = useState(0);

  const variant: Variant = section.variants.find((v) => v.key === variantKey) ?? section.variants[0];
  const { refreshQuota } = live;
  useEffect(() => {
    void refreshQuota().catch(() => undefined);
  }, [refreshQuota]);

  // Cycle the "what we're checking" lines while scoring.
  useEffect(() => {
    if (live.status !== "evaluating") return;
    setStep(0);
    const id = setInterval(() => setStep((s) => Math.min(s + 1, 3)), 3500);
    return () => clearInterval(id);
  }, [live.status]);

  const unlimited = live.quota?.unlimited === true;
  const isVip = live.quota?.plan === "vip";
  const outOfSessions = !unlimited && live.quota?.remaining === 0;
  const needsVip = variant.vip === true && live.quota !== null && !isVip;
  const quotaLabel = (q: NonNullable<typeof live.quota>, short: boolean) =>
    q.unlimited
      ? q.plan === "vip"
        ? "👑 VIP · unlimited"
        : "⭐ Premium · unlimited"
      : short
        ? `${q.remaining}/${q.limit} sessions left today`
        : `${q.remaining} of ${q.limit} sessions left today`;
  const missingSchool = section.needsSchool && (!university.trim() || !major.trim());

  const begin = () => {
    savePrefs({
      ...loadPrefs(),
      variants: { ...loadPrefs().variants, [section.id]: variant.key },
      voice,
      uzbek,
      university,
      major,
    });
    void live.start({
      scenario: variant.key,
      voice,
      uzbek,
      university: section.needsSchool ? university.trim() : "",
      major: section.needsSchool ? major.trim() : "",
    });
  };

  // ---------- setup / error ----------
  if (live.status === "idle" || live.status === "error") {
    return (
      <div className="space-y-4 pb-6">
        <div className={`relative overflow-hidden rounded-3xl bg-gradient-to-br p-5 text-white shadow-lg ${section.gradient}`}>
          <div className="absolute -right-6 -top-6 h-28 w-28 rounded-full bg-white/10" />
          <div className="absolute -bottom-10 right-10 h-24 w-24 rounded-full bg-white/10" />
          <div className="relative flex items-start justify-between gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/20 backdrop-blur">
              <Icon name={section.icon} size={22} />
            </span>
            {live.quota && (
              <span className="rounded-full bg-white/20 px-2.5 py-1 text-[11px] font-semibold backdrop-blur">
                {quotaLabel(live.quota, true)}
              </span>
            )}
          </div>
          <h1 className="relative mt-3 text-xl font-bold">{section.title}</h1>
          <p className="relative mt-1 text-sm leading-relaxed text-white/85">{section.description}</p>
        </div>

        {live.status === "error" && live.error && (
          <Card variant="subtle" className="border-danger/40">
            <div className="flex gap-2 text-sm text-danger">
              <Icon name="error" size={18} className="shrink-0" />
              <span>{live.error}</span>
            </div>
          </Card>
        )}

        {section.variants.length > 1 && (
          <div>
            <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">{section.variantLabel}</h2>
            <VariantPicker section={section} value={variant.key} onChange={setVariantKey} gender={voice} />
            {variant.warning && <RoleplayWarning text={variant.warning} className="mt-2" />}
          </div>
        )}

        <div>
          <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">AI voice</h2>
          <VoicePicker value={voice} onChange={setVoice} />
        </div>

        <UzbekToggle value={uzbek} onChange={setUzbek} />

        {section.needsSchool && (
          <Card>
            <label className="block text-sm font-medium text-content-primary" htmlFor="us-uni">
              Target university
            </label>
            <input
              id="us-uni"
              value={university}
              maxLength={120}
              placeholder="e.g. Stanford University"
              onChange={(e) => setUniversity(e.target.value)}
              className="input-base mt-1"
            />
            <label className="mt-3 block text-sm font-medium text-content-primary" htmlFor="us-major">
              Intended major
            </label>
            <input
              id="us-major"
              value={major}
              maxLength={120}
              placeholder="e.g. Computer Science"
              onChange={(e) => setMajor(e.target.value)}
              className="input-base mt-1"
            />
          </Card>
        )}

        <Card variant="subtle">
          <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-content-faint">
            <Icon name="sparkles" size={14} /> Tips
          </h3>
          <ul className="space-y-1.5">
            {section.tips.map((tip) => (
              <li key={tip} className="flex gap-2 text-xs leading-relaxed text-content-muted">
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-accent" />
                {tip}
              </li>
            ))}
          </ul>
        </Card>

        <div className="space-y-2">
          {needsVip ? (
            <Button fullWidth size="lg" onClick={() => navigate(ROUTES.VIP_CHECKOUT)}>
              <Icon name="crown" size={18} />
              VIP only · Get VIP
            </Button>
          ) : outOfSessions ? (
            <Button fullWidth size="lg" onClick={() => navigate(ROUTES.PREMIUM_CHECKOUT)}>
              <Icon name="star-filled" size={18} />
              Free sessions used · Get Premium
            </Button>
          ) : (
            <Button fullWidth size="lg" onClick={begin} disabled={missingSchool}>
              <Icon name="mic" size={18} />
              {isVip ? "Start speaking · VIP" : unlimited ? "Start speaking · Premium" : "Start speaking · Free"}
            </Button>
          )}
          <p className="flex items-center justify-center gap-1.5 text-[11px] text-content-faint">
            <Icon name="headphones" size={13} /> Headphones and a quiet room work best · about {variant.minutes} min
          </p>
        </div>
      </div>
    );
  }

  // ---------- connecting ----------
  if (live.status === "connecting") {
    return (
      <div className="flex h-[calc(100dvh-12rem)] flex-col items-center justify-center text-center">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ repeat: Infinity, duration: 1.5, ease: "linear" }}
          className="mb-5 h-14 w-14 rounded-full border-4 border-accent/20 border-t-accent"
        />
        <h2 className="text-base font-semibold text-content-primary">Connecting…</h2>
        <p className="mt-1 text-xs text-content-muted">Allow microphone access if asked.</p>
      </div>
    );
  }

  // ---------- live ----------
  if (live.status === "live" || live.status === "ending") {
    return <LiveRoom live={live} section={section} variant={variant} gender={voice} />;
  }

  // ---------- scoring ----------
  if (live.status === "evaluating") {
    const steps = SCORING_STEPS[section.id];
    return (
      <div className="flex h-[calc(100dvh-12rem)] flex-col items-center justify-center px-4 text-center">
        <Avatar emotion="happy" gender={voice} glasses={section.id !== "daily"} size={110} />
        <h2 className="mt-4 text-lg font-bold text-content-primary">Scoring your session…</h2>
        <div className="mt-4 w-full max-w-xs space-y-2 text-left">
          {steps.map((s, i) => (
            <motion.div
              key={s}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: i <= step ? 1 : 0.35, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className="flex items-center gap-2 text-sm"
            >
              {i < step ? (
                <Icon name="success" size={16} className="text-success" />
              ) : i === step ? (
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-accent/30 border-t-accent" />
              ) : (
                <span className="h-4 w-4 rounded-full border-2 border-border" />
              )}
              <span className={i <= step ? "text-content-primary" : "text-content-faint"}>{s}</span>
            </motion.div>
          ))}
        </div>
        <p className="mt-5 text-xs text-content-faint">Usually 5–20 seconds. You can leave: it will be saved to your history.</p>
      </div>
    );
  }

  // ---------- ended ----------
  const aiName = live.persona?.name ?? "AI";
  return (
    <div className="space-y-4 pb-6">
      <AnimatePresence mode="wait">
        {live.evaluation ? (
          <motion.div key="report" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
            <EvaluationReport evaluation={live.evaluation} />
          </motion.div>
        ) : (
          <motion.div key="issue" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <Card variant="glow" className="py-6 text-center">
              <Icon name={live.evaluationIssue === "failed" ? "warning" : "info"} size={30} className="mx-auto text-accent" />
              <h2 className="mt-2 text-lg font-bold text-content-primary">
                {live.evaluationIssue === "failed"
                  ? "We couldn't score it yet"
                  : live.evaluationIssue === "too_short"
                    ? "Too short to score"
                    : "Session finished"}
              </h2>
              <p className="mx-auto mt-1 max-w-xs text-sm text-content-muted">
                {live.evaluationIssue === "failed"
                  ? "Our scoring service is busy. Your session is saved, so try again now or later from History."
                  : live.evaluationIssue === "too_short"
                    ? "Give a few full answers next time and you'll get a detailed score and feedback."
                    : "Your session was saved to your history."}
              </p>
              {live.evaluationIssue === "failed" && live.sessionId !== null && (
                <Button className="mt-4" onClick={() => void live.retryEvaluation()} isLoading={live.retrying}>
                  Try scoring again
                </Button>
              )}
              {live.error && <p className="mt-3 text-xs text-danger">{live.error}</p>}
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {live.endReason === "time_limit" && (
        <p className="px-1 text-center text-xs text-content-muted">You reached the time limit for this session.</p>
      )}
      {!live.counted && (
        <Card variant="subtle" className="flex gap-2 text-xs text-content-muted">
          <Icon name="info" size={16} className="shrink-0 text-accent" />
          <span>
            The AI couldn’t hear enough of your speech, so this session didn’t use up one of your daily sessions.
            Check your microphone and try again.
          </span>
        </Card>
      )}

      {live.transcript.length > 0 && (
        <details className="group rounded-2xl border border-border bg-surface-elevated p-4">
          <summary className="flex cursor-pointer list-none items-center justify-between text-sm font-semibold text-content-primary">
            Transcript
            <Icon name="chevron-down" size={16} className="text-content-muted transition-transform group-open:rotate-180" />
          </summary>
          <div className="mt-3">
            <TranscriptView turns={live.transcript} aiName={aiName} />
          </div>
        </details>
      )}

      <div className="grid grid-cols-2 gap-2">
        <Button variant="secondary" onClick={() => navigate(ROUTES.UNISPEAK_HISTORY)}>
          <Icon name="history" size={16} /> History
        </Button>
        <Button onClick={live.reset}>Practice again</Button>
      </div>
      {live.quota && (
        <p className="text-center text-[11px] text-content-faint">
          {quotaLabel(live.quota, false)}
        </p>
      )}
    </div>
  );
}
