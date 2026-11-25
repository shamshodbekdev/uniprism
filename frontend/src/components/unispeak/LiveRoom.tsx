import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { Avatar } from "@/components/unispeak/Avatar";
import { RoleplayWarning } from "@/components/unispeak/RoleplayWarning";
import { StageCard } from "@/components/unispeak/StageCard";
import { TranscriptView } from "@/components/unispeak/TranscriptView";
import type { useUniSpeakSession } from "@/hooks/useUniSpeakSession";
import { formatClock, type Gender, type Section, type StageInfo, type Variant } from "@/lib/unispeak";

type Live = ReturnType<typeof useUniSpeakSession>;

interface LiveRoomProps {
  live: Live;
  section: Section;
  variant: Variant;
  gender: Gender;
}

export function LiveRoom({ live, section, variant, gender }: LiveRoomProps) {
  const ending = live.status === "ending" || live.finished;
  const name = live.persona?.name ?? "AI";
  const stage = live.stage;
  const phase = stage?.phase ?? "talk";
  const card = stage?.card ?? null;
  const lowTime = live.secondsLeft < 60;
  const scripted = phase === "answer" || phase === "prep";
  const progressParts = live.parts.filter((p) => p !== "Finish");
  const scrollRef = useRef<HTMLDivElement>(null);
  const cardKey = card ? `${card.kind}:${card.title}` : "";
  const done = section.id === "daily" ? "Lesson complete" : "Test complete";

  // A new task card (picture, cue card, statement) scrolls into view.
  useEffect(() => {
    if (cardKey) scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" });
  }, [cardKey]);

  return (
    <div className="flex h-[calc(100dvh-9.5rem)] flex-col">
      {/* Header: section + overall time */}
      <div className="mb-2 flex items-center justify-between gap-2 px-1">
        <span className="flex min-w-0 items-center gap-1.5">
          <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gradient-to-br text-white ${section.gradient}`}>
            <Icon name={section.icon} size={13} />
          </span>
          <span className="truncate text-sm font-semibold text-content-primary">
            {section.title} · {variant.title}
          </span>
        </span>
        <span
          className={`flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold tabular-nums ${
            lowTime ? "bg-danger/10 text-danger" : "bg-surface-subtle text-content-muted"
          }`}
          aria-label="Time left in this session"
        >
          <span className={`h-1.5 w-1.5 rounded-full ${lowTime ? "bg-danger" : "bg-success"} animate-pulse`} />
          {formatClock(live.secondsLeft)}
        </span>
      </div>

      {progressParts.length > 1 && <PartProgress parts={progressParts} current={stage?.part} done={live.finished} />}

      {/* Examiner */}
      <div className={`flex items-center ${card ? "gap-3 px-1 pb-2" : "flex-col pb-2 pt-1"}`}>
        <Avatar
          emotion={live.emotion}
          gender={gender}
          glasses={section.id !== "daily"}
          getLevel={live.getModelLevel}
          speaking={live.modelSpeaking}
          size={card ? 56 : 120}
        />
        <div className={card ? "min-w-0" : "text-center"}>
          <p className="mt-1 text-sm font-semibold text-content-primary">{name}</p>
          <p className="text-xs text-content-muted" aria-live="polite">
            {statusLine(live, name, done)}
          </p>
        </div>
      </div>

      {variant.warning && <RoleplayWarning text={variant.warning} className="mb-2" />}

      {live.notHeard && (
        <div className="mb-2 flex gap-2 rounded-xl border border-warning/40 bg-warning/10 p-2.5 text-xs text-content-primary">
          <Icon name="warning" size={16} className="shrink-0 text-warning" />
          <span>
            {name} can’t hear your words clearly. Move closer to the mic or check your connection. If
            it keeps happening, finish: sessions the AI couldn’t hear don’t use up your daily limit.
          </span>
        </div>
      )}

      {/* Task card + transcript */}
      <div ref={scrollRef} className="min-h-0 flex-1 space-y-3 overflow-y-auto rounded-2xl border border-border bg-surface-subtle p-3">
        {card && <StageCard card={card} />}
        <TranscriptView
          turns={live.transcript}
          aiName={name}
          follow={!card}
          emptyText={scripted ? "Your answers appear here once each one is recorded." : undefined}
        />
      </div>

      {/* Phase controls */}
      {stage && scripted && !ending && <PhasePanel live={live} stage={stage} />}

      <div className="mt-3 flex items-center gap-2">
        {!scripted && <MuteButton live={live} disabled={ending} />}
        <Button fullWidth variant={live.finished ? "primary" : "danger"} onClick={live.stop} disabled={ending}>
          <Icon name={live.finished ? "success" : "phone-off"} size={16} />{" "}
          {live.finished ? done : ending ? "Finishing…" : "Finish & get my score"}
        </Button>
      </div>
    </div>
  );
}

function statusLine(live: Live, name: string, done: string): string {
  if (live.finished) return `${done}! Getting your score…`;
  if (live.status === "ending") return "Wrapping up…";
  switch (live.stage?.phase) {
    case "prep":
      return "Preparation time: your mic is off";
    case "answer":
      return "Your answer is being recorded";
    case "closing":
      return `${name} is wrapping up…`;
    case "listen":
      return live.modelSpeaking ? `${name} is speaking… listen` : "Listen…";
    default:
      if (live.modelSpeaking) return `${name} is speaking…`;
      return live.muted ? "You're muted" : "Your turn: speak any time";
  }
}

function PartProgress({ parts, current, done }: { parts: string[]; current?: string; done: boolean }) {
  const at = done ? parts.length : Math.max(0, parts.indexOf(current ?? ""));
  return (
    <div className="mb-2 flex gap-1 px-1" aria-label="Test progress">
      {parts.map((p, i) => (
        <div key={p} className="min-w-0 flex-1">
          <div
            className={`h-1 rounded-full ${
              i < at ? "bg-success" : i === at ? "bg-accent" : "bg-border"
            }`}
          />
          <p
            className={`mt-0.5 truncate text-center text-[10px] font-semibold ${
              i === at ? "text-accent" : "text-content-faint"
            }`}
          >
            {p}
          </p>
        </div>
      ))}
    </div>
  );
}

function PhasePanel({ live, stage }: { live: Live; stage: StageInfo }) {
  const total = stage.seconds ?? 0;
  const left = live.stageSecondsLeft;
  const prep = stage.phase === "prep";
  const ring = Math.min(1, live.micLevel * 8);
  return (
    <div className="mt-3 rounded-2xl border border-border bg-surface-elevated p-3 shadow-sm">
      <div className="flex items-center gap-3">
        <Countdown left={left} total={total} tone={prep ? "text-gold" : "text-accent"} />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] font-bold uppercase tracking-wider text-content-faint">
            {stage.part} · {stage.label}
          </p>
          <p className="text-sm font-semibold text-content-primary">
            {prep ? "Plan what you'll say" : "Speak now"}
          </p>
          {prep ? (
            <p className="text-xs text-content-muted">Your mic is off while you prepare.</p>
          ) : (
            <div className="mt-1 flex items-center gap-1.5">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-danger opacity-60" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-danger" />
              </span>
              <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-subtle">
                <div className="h-full rounded-full bg-accent transition-[width] duration-100" style={{ width: `${ring * 100}%` }} />
              </div>
            </div>
          )}
        </div>
      </div>
      <div className="mt-3 flex gap-2">
        {!prep && live.uzbek && (
          <Button variant="secondary" size="sm" onClick={live.askHelp} className="shrink-0">
            🇺🇿 Explain in Uzbek
          </Button>
        )}
        <Button size="sm" fullWidth onClick={live.next}>
          {prep ? "I'm ready: start speaking" : "I've finished · Next"}
          <Icon name="arrow-right" size={14} />
        </Button>
      </div>
    </div>
  );
}

function Countdown({ left, total, tone }: { left: number; total: number; tone: string }) {
  const r = 22;
  const c = 2 * Math.PI * r;
  const frac = total > 0 ? Math.max(0, Math.min(1, left / total)) : 0;
  return (
    <div className={`relative h-14 w-14 shrink-0 ${tone}`} role="timer" aria-label={`${left} seconds left`}>
      <svg viewBox="0 0 56 56" className="h-14 w-14 -rotate-90">
        <circle cx="28" cy="28" r={r} fill="none" stroke="currentColor" strokeOpacity={0.15} strokeWidth="5" />
        <circle
          cx="28"
          cy="28"
          r={r}
          fill="none"
          stroke="currentColor"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - frac)}
          style={{ transition: "stroke-dashoffset 0.3s linear" }}
        />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-sm font-bold tabular-nums text-content-primary">
        {formatClock(left)}
      </span>
    </div>
  );
}

function MuteButton({ live, disabled }: { live: Live; disabled: boolean }) {
  const ring = Math.min(1, live.micLevel * 8); // speech RMS is ~0.02-0.15
  return (
    <button
      type="button"
      onClick={live.toggleMute}
      disabled={disabled}
      aria-label={live.muted ? "Unmute microphone" : "Mute microphone"}
      className={`relative flex h-12 w-12 shrink-0 items-center justify-center rounded-full border transition-colors disabled:opacity-50 ${
        live.muted ? "border-danger bg-danger/10 text-danger" : "border-border bg-surface-elevated text-content-primary"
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
  );
}
