import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon } from "@/components/icons";
import {
  CEFR_EXAM_LEVELS,
  CEFR_LEVELS,
  CEFR_MAX_POINTS,
  CEFR_THRESHOLDS,
  ratio,
  toneFor,
  type Evaluation,
} from "@/lib/unispeak";

const RING_COLORS = { good: "#2E7D5B", ok: "#E8A33D", meh: "#D97706", bad: "#B91C1C" };

function ringColor(r: number): string {
  if (r >= 0.78) return RING_COLORS.good;
  if (r >= 0.6) return RING_COLORS.ok;
  if (r >= 0.45) return RING_COLORS.meh;
  return RING_COLORS.bad;
}

/** Circular score: value out of max, big label in the middle. */
function Ring({ value, max, label, unit }: { value: number; max: number; label: string; unit: string }) {
  const size = 148;
  const r = size / 2 - 11;
  const c = 2 * Math.PI * r;
  const share = ratio(value, max);
  const color = ringColor(share);
  return (
    <div className="relative mx-auto flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle cx={size / 2} cy={size / 2} r={r} stroke="currentColor" strokeWidth="9" fill="none" className="text-border" />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={color}
          strokeWidth="9"
          fill="none"
          strokeLinecap="round"
          strokeDasharray={c}
          initial={{ strokeDashoffset: c }}
          animate={{ strokeDashoffset: c - share * c }}
          transition={{ duration: 1.1, ease: "easeOut" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <motion.span
          initial={{ opacity: 0, scale: 0.6 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.3 }}
          className="text-4xl font-bold tabular-nums"
          style={{ color }}
        >
          {label}
        </motion.span>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-content-faint">{unit}</span>
      </div>
    </div>
  );
}

/** Half-circle gauge for the visa approval chance. */
function Gauge({ value, label }: { value: number; label: string }) {
  const r = 70;
  const half = Math.PI * r;
  const color = ringColor(value / 100);
  return (
    <div className="relative mx-auto h-[100px] w-[180px]">
      <svg viewBox="0 0 180 100" className="h-full w-full">
        <path d="M20 90 A70 70 0 0 1 160 90" stroke="currentColor" strokeWidth="12" fill="none" className="text-border" strokeLinecap="round" />
        <motion.path
          d="M20 90 A70 70 0 0 1 160 90"
          stroke={color}
          strokeWidth="12"
          fill="none"
          strokeLinecap="round"
          strokeDasharray={half}
          initial={{ strokeDashoffset: half }}
          animate={{ strokeDashoffset: half - (value / 100) * half }}
          transition={{ duration: 1.1, ease: "easeOut" }}
        />
      </svg>
      <div className="absolute inset-x-0 bottom-0 flex flex-col items-center">
        <span className="text-4xl font-bold tabular-nums" style={{ color }}>
          {label}
        </span>
      </div>
    </div>
  );
}

function CefrLadder({ level, points, max }: { level: string; points: number; max: number }) {
  // Older reports could reach C2; the national exam tops out at C1.
  const levels: readonly string[] = level === "C2" ? CEFR_LEVELS : CEFR_EXAM_LEVELS;
  return (
    <div>
      <div className="flex items-end justify-center gap-1.5">
        {levels.map((l, i) => {
          const active = l === level;
          const reached = levels.indexOf(level) >= i;
          return (
            <motion.div
              key={l}
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 22 + i * 12, opacity: 1 }}
              transition={{ delay: 0.08 * i, type: "spring", stiffness: 160, damping: 18 }}
              className={`flex w-10 items-start justify-center rounded-t-lg pt-1 text-[11px] font-bold ${
                active
                  ? "bg-accent-gradient text-white shadow-accent"
                  : reached
                    ? "bg-accent/25 text-accent"
                    : "bg-surface-subtle text-content-faint"
              }`}
            >
              {l}
            </motion.div>
          );
        })}
      </div>
      <div className="mt-4">
        <div className="relative h-2 overflow-hidden rounded-full bg-border">
          <motion.div
            className="h-full rounded-full bg-accent-gradient"
            initial={{ width: 0 }}
            animate={{ width: `${(points / max) * 100}%` }}
            transition={{ duration: 1, ease: "easeOut" }}
          />
          {Object.entries(CEFR_THRESHOLDS)
            .filter(([, t]) => t > 0 && max === CEFR_MAX_POINTS) // older reports used another scale
            .map(([l, t]) => (
              <span key={l} className="absolute top-0 h-full w-px bg-surface-primary/80" style={{ left: `${(t / max) * 100}%` }} />
            ))}
        </div>
        <div className="mt-1 flex justify-between text-[10px] text-content-faint">
          <span>0</span>
          <span className="font-semibold text-content-primary">{points} / {max} points</span>
          <span>{max}</span>
        </div>
      </div>
    </div>
  );
}

function Headline({ evaluation }: { evaluation: Evaluation }) {
  const h = evaluation.headline;
  if (evaluation.mode === "cefr") {
    return (
      <>
        <p className="text-center text-xs font-semibold uppercase tracking-wider text-content-faint">Your CEFR level</p>
        <p className="mb-3 text-center text-5xl font-bold text-content-primary">{h.label}</p>
        <CefrLadder level={h.label} points={h.value} max={h.max || CEFR_MAX_POINTS} />
      </>
    );
  }
  if (evaluation.mode === "visa") {
    const tone = toneFor(h.value / 100);
    return (
      <>
        <p className="mb-2 text-center text-xs font-semibold uppercase tracking-wider text-content-faint">Estimated approval chance</p>
        <Gauge value={h.value} label={h.label} />
        <div className="mt-3 flex justify-center">
          <span className={`rounded-full px-3 py-1 text-xs font-bold ${tone.soft} ${tone.text}`}>{evaluation.verdict}</span>
        </div>
      </>
    );
  }
  const unit = evaluation.mode === "ielts" ? "Band / 9" : "out of 100";
  return (
    <>
      <Ring value={h.value} max={h.max} label={h.label} unit={unit} />
      {h.caption && <p className="mt-2 text-center text-sm font-semibold text-content-primary">{h.caption}</p>}
      {evaluation.estimated_cefr && (
        <div className="mt-2 flex justify-center">
          <span className="rounded-full bg-accent-soft px-3 py-1 text-xs font-semibold text-accent">
            ≈ CEFR {evaluation.estimated_cefr}
          </span>
        </div>
      )}
    </>
  );
}

function BulletList({ items, kind }: { items: string[]; kind: "good" | "bad" | "tip" }) {
  const icon = kind === "good" ? "check" : kind === "bad" ? "warning" : "arrow-right";
  const color = kind === "good" ? "text-success" : kind === "bad" ? "text-danger" : "text-accent";
  return (
    <ul className="space-y-2">
      {items.map((s, i) => (
        <li key={i} className="flex gap-2 text-sm leading-relaxed text-content-muted">
          <Icon name={icon} size={16} className={`mt-0.5 shrink-0 ${color}`} />
          <span>{s}</span>
        </li>
      ))}
    </ul>
  );
}

export function EvaluationReport({ evaluation }: { evaluation: Evaluation }) {
  const isVisa = evaluation.mode === "visa";
  return (
    <div className="space-y-4">
      <Card variant="glow" className="py-6">
        <Headline evaluation={evaluation} />
        {evaluation.summary && (
          <p className="mt-4 text-center text-sm leading-relaxed text-content-muted">{evaluation.summary}</p>
        )}
        {evaluation.summary_uz && (
          <p lang="uz" className="mt-2 text-center text-sm leading-relaxed text-content-muted">
            🇺🇿 {evaluation.summary_uz}
          </p>
        )}
      </Card>

      {evaluation.learned && evaluation.learned.length > 0 && (
        <Card>
          <h3 className="mb-1 text-sm font-semibold text-content-primary">Today you learned</h3>
          <p lang="uz" className="mb-3 text-xs text-content-faint">
            Bugun biz shu narsalarni o‘rgandik
          </p>
          <BulletList items={evaluation.learned} kind="good" />
        </Card>
      )}

      <Card>
        <h3 className="mb-3 text-sm font-semibold text-content-primary">
          {evaluation.mode === "ielts" ? "Official criteria" : "Breakdown"}
        </h3>
        <div className="space-y-4">
          {evaluation.criteria.map((c, i) => {
            const tone = toneFor(ratio(c.score, c.max));
            return (
              <div key={c.key}>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-content-primary">{c.name}</span>
                  <span className={`font-bold tabular-nums ${tone.text}`}>
                    {c.score}
                    <span className="font-medium text-content-faint"> / {c.max}</span>
                  </span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-border">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${ratio(c.score, c.max) * 100}%` }}
                    transition={{ duration: 0.7, delay: 0.1 * i, ease: "easeOut" }}
                    className={`h-full rounded-full ${tone.bar}`}
                  />
                </div>
                {c.feedback && <p className="mt-1.5 text-xs leading-relaxed text-content-muted">{c.feedback}</p>}
              </div>
            );
          })}
        </div>
      </Card>

      {isVisa && (evaluation.reasons_for.length > 0 || evaluation.reasons_against.length > 0) && (
        <Card>
          {evaluation.reasons_for.length > 0 && (
            <>
              <h3 className="mb-2 text-sm font-semibold text-success">Working for you</h3>
              <BulletList items={evaluation.reasons_for} kind="good" />
            </>
          )}
          {evaluation.reasons_against.length > 0 && (
            <>
              <h3 className={`mb-2 text-sm font-semibold text-danger ${evaluation.reasons_for.length ? "mt-4" : ""}`}>
                Red flags for the officer
              </h3>
              <BulletList items={evaluation.reasons_against} kind="bad" />
            </>
          )}
        </Card>
      )}

      {evaluation.strengths.length > 0 && (
        <Card>
          <h3 className="mb-2 text-sm font-semibold text-success">Strengths</h3>
          <BulletList items={evaluation.strengths} kind="good" />
        </Card>
      )}

      {evaluation.improvements.length > 0 && (
        <Card>
          <h3 className="mb-2 text-sm font-semibold text-content-primary">
            {isVisa ? "How to improve your chances" : "How to improve"}
          </h3>
          <BulletList items={evaluation.improvements} kind="tip" />
        </Card>
      )}

      {evaluation.corrections.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-content-primary">Say it better</h3>
          <div className="space-y-3">
            {evaluation.corrections.map((c, i) => (
              <div key={i} className="rounded-xl border border-border bg-surface-subtle p-3">
                <p className="text-xs text-content-faint">You said</p>
                <p className="text-sm text-danger/90 line-through decoration-danger/40">{c.original}</p>
                <p className="mt-2 text-xs text-content-faint">Better</p>
                <p className="text-sm font-medium text-success">{c.better}</p>
                {c.note && <p className="mt-1.5 text-xs text-content-muted">{c.note}</p>}
              </div>
            ))}
          </div>
        </Card>
      )}

      <p className="flex gap-1.5 px-1 text-[11px] leading-relaxed text-content-faint">
        <Icon name="info" size={13} className="mt-0.5 shrink-0" />
        <span>
          {isVisa
            ? "A practice estimate based only on this interview, not an official decision. Always follow the embassy's official requirements."
            : "An AI practice estimate, not an official exam result."}
          {!evaluation.audio_used && " Pronunciation was estimated from the transcript only."}
        </span>
      </p>
    </div>
  );
}
