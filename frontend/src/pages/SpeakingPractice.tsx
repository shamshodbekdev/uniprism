import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import {
  useLiveInterview,
  type PersonaId,
  type TranscriptTurn,
} from "@/hooks/useLiveInterview";

interface Persona {
  id: PersonaId;
  name: string;
  tagline: string;
  icon: IconName;
  needsSchool: boolean;
}

// Keep ids in sync with LIVE_PERSONAS in backend/app/integrations/gemini/prompts/interview.py.
const PERSONAS: Persona[] = [
  {
    id: "friendly_officer",
    name: "Friendly Admissions Officer",
    tagline: "Warm, encouraging. Great for a first run.",
    icon: "user",
    needsSchool: true,
  },
  {
    id: "tough_tutor",
    name: "Tough Oxbridge Tutor",
    tagline: "Probes your reasoning and pushes back.",
    icon: "target",
    needsSchool: true,
  },
  {
    id: "ielts_examiner",
    name: "IELTS Speaking Examiner",
    tagline: "Full Part 1, 2 and 3 practice test.",
    icon: "globe",
    needsSchool: false,
  },
];

function personaById(id: PersonaId): Persona {
  return PERSONAS.find((p) => p.id === id) ?? PERSONAS[0];
}

function formatClock(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function Transcript({ turns, persona }: { turns: TranscriptTurn[]; persona: Persona }) {
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  if (turns.length === 0) {
    return (
      <p className="py-6 text-center text-xs text-content-faint">
        The conversation will appear here as you talk.
      </p>
    );
  }
  return (
    <div className="space-y-2">
      {turns.map((t, i) => (
        <div key={i} className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}>
          <div
            className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
              t.role === "user"
                ? "rounded-br-sm bg-accent text-white"
                : "rounded-bl-sm border border-border bg-surface-elevated text-content-primary"
            }`}
          >
            {t.role === "model" && (
              <span className="mb-0.5 block text-[10px] font-semibold uppercase tracking-wider text-content-faint">
                {persona.name}
              </span>
            )}
            {t.text.trim()}
          </div>
        </div>
      ))}
      <div ref={endRef} />
    </div>
  );
}

export default function SpeakingPractice() {
  const live = useLiveInterview();
  const [personaId, setPersonaId] = useState<PersonaId>("friendly_officer");
  const [university, setUniversity] = useState("MIT");
  const [major, setMajor] = useState("Computer Science");
  const persona = personaById(personaId);

  const { refreshQuota } = live;
  useEffect(() => {
    void refreshQuota().catch(() => undefined);
  }, [refreshQuota]);

  const quotaLeft = live.quota?.remaining;
  const outOfSessions = quotaLeft === 0;

  const begin = () =>
    void live.start({
      persona: personaId,
      university: persona.needsSchool ? university : "",
      major: persona.needsSchool ? major : "",
    });

  // ---------- setup / error ----------
  if (live.status === "idle" || live.status === "error") {
    return (
      <div className="space-y-4 pb-24">
        <Card>
          <div className="flex items-start justify-between gap-3">
            <div>
              <h1 className="text-base font-semibold text-content-primary">Speaking Practice</h1>
              <p className="mt-1 text-xs text-content-muted">
                Talk out loud with an AI interviewer, live, in English.
              </p>
            </div>
            {live.quota && (
              <span
                className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                  outOfSessions ? "bg-danger/10 text-danger" : "bg-accent-soft text-accent"
                }`}
              >
                {live.quota.remaining}/{live.quota.limit} left today
              </span>
            )}
          </div>
        </Card>

        {live.status === "error" && live.error && (
          <Card variant="subtle" className="border-danger/40">
            <div className="flex gap-2 text-sm text-danger">
              <Icon name="error" size={18} className="shrink-0" />
              <span>{live.error}</span>
            </div>
          </Card>
        )}

        <div className="space-y-2" role="radiogroup" aria-label="Choose your interviewer">
          {PERSONAS.map((p) => {
            const selected = p.id === personaId;
            return (
              <button
                key={p.id}
                type="button"
                role="radio"
                aria-checked={selected}
                onClick={() => setPersonaId(p.id)}
                className={`flex w-full items-center gap-3 rounded-2xl border p-3 text-left transition-colors ${
                  selected
                    ? "border-accent bg-accent-soft"
                    : "border-border bg-surface-elevated hover:border-accent/40"
                }`}
              >
                <div
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${
                    selected ? "bg-accent text-white" : "bg-surface-subtle text-content-muted"
                  }`}
                >
                  <Icon name={p.icon} size={18} />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-content-primary">{p.name}</p>
                  <p className="text-xs text-content-muted">{p.tagline}</p>
                </div>
                {selected && <Icon name="check" size={18} className="shrink-0 text-accent" />}
              </button>
            );
          })}
        </div>

        {persona.needsSchool && (
          <Card>
            <label className="block text-sm font-medium text-content-primary" htmlFor="sp-uni">
              Target University
            </label>
            <input
              id="sp-uni"
              value={university}
              maxLength={120}
              onChange={(e) => setUniversity(e.target.value)}
              className="input-base mt-1"
            />
            <label className="mt-3 block text-sm font-medium text-content-primary" htmlFor="sp-major">
              Intended Major
            </label>
            <input
              id="sp-major"
              value={major}
              maxLength={120}
              onChange={(e) => setMajor(e.target.value)}
              className="input-base mt-1"
            />
          </Card>
        )}

        <p className="flex items-center gap-1.5 px-1 text-xs text-content-faint">
          <Icon name="info" size={14} /> Use headphones and a quiet room for the best results. Up to
          10 minutes per session.
        </p>

        <Button fullWidth onClick={begin} disabled={outOfSessions}>
          {outOfSessions ? "No sessions left today" : "Start Speaking · Free"}
        </Button>
      </div>
    );
  }

  // ---------- connecting ----------
  if (live.status === "connecting") {
    return (
      <div className="flex h-[calc(100vh-12rem)] flex-col items-center justify-center pb-24 text-center">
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

  // ---------- live / ending ----------
  if (live.status === "live" || live.status === "ending") {
    const ending = live.status === "ending";
    const ring = Math.min(1, live.micLevel * 8); // speech RMS is ~0.02-0.15
    return (
      <div className="flex h-[calc(100vh-9rem)] flex-col pb-24">
        <div className="mb-3 flex items-center justify-between px-1">
          <span className="text-sm font-semibold text-content-primary">{persona.name}</span>
          <span
            className={`flex items-center gap-1 text-sm font-semibold tabular-nums ${
              live.secondsLeft < 60 ? "text-danger" : "text-content-muted"
            }`}
          >
            <Icon name="clock" size={14} /> {formatClock(live.secondsLeft)}
          </span>
        </div>

        <div className="mb-3 flex flex-col items-center py-2">
          <motion.div
            animate={live.modelSpeaking ? { scale: [1, 1.08, 1] } : { scale: 1 }}
            transition={{ repeat: live.modelSpeaking ? Infinity : 0, duration: 1.2 }}
            className={`flex h-20 w-20 items-center justify-center rounded-full ${
              live.modelSpeaking ? "bg-accent text-white shadow-accent" : "bg-accent-soft text-accent"
            }`}
          >
            <Icon name={persona.icon} size={32} />
          </motion.div>
          <p className="mt-2 text-xs font-medium text-content-muted" aria-live="polite">
            {ending
              ? "Wrapping up…"
              : live.modelSpeaking
                ? "Speaking…"
                : live.muted
                  ? "You're muted"
                  : "Listening…"}
          </p>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto rounded-xl border border-border bg-surface-subtle p-3">
          <Transcript turns={live.transcript} persona={persona} />
        </div>

        <div className="mt-3 flex items-center gap-2">
          <button
            type="button"
            onClick={live.toggleMute}
            disabled={ending}
            aria-label={live.muted ? "Unmute microphone" : "Mute microphone"}
            className={`relative flex h-12 w-12 shrink-0 items-center justify-center rounded-full border transition-colors disabled:opacity-50 ${
              live.muted
                ? "border-danger bg-danger/10 text-danger"
                : "border-border bg-surface-elevated text-content-primary"
            }`}
          >
            {!live.muted && (
              <span
                className="absolute inset-0 rounded-full border-2 border-accent transition-transform duration-100"
                style={{ transform: `scale(${1 + ring * 0.35})`, opacity: ring }}
              />
            )}
            <Icon name={live.muted ? "mic-off" : "mic"} size={20} />
          </button>
          <Button fullWidth variant="danger" onClick={live.stop} disabled={ending}>
            <Icon name="phone-off" size={16} /> {ending ? "Finishing…" : "End Interview"}
          </Button>
        </div>
      </div>
    );
  }

  // ---------- ended ----------
  const cutShort = live.endReason === "time_limit";
  return (
    <div className="space-y-4 pb-24">
      <Card variant="glow" className="py-5 text-center">
        <Icon name="success" size={32} className="mx-auto text-accent" />
        <h2 className="mt-2 text-lg font-bold text-content-primary">Session complete</h2>
        <p className="mt-1 text-xs text-content-muted">
          {cutShort ? "You reached the 10-minute limit. " : ""}
          {live.quota
            ? `${live.quota.remaining} of ${live.quota.limit} sessions left today.`
            : "Saved to your history."}
        </p>
      </Card>

      {live.error && (
        <Card variant="subtle">
          <p className="text-sm text-danger">{live.error}</p>
        </Card>
      )}

      <Card>
        <h3 className="mb-3 text-sm font-semibold text-content-primary">Transcript</h3>
        <Transcript turns={live.transcript} persona={persona} />
      </Card>

      <Button fullWidth onClick={live.reset}>
        Practice Again
      </Button>
    </div>
  );
}
