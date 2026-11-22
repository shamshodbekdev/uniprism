import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { Avatar } from "@/components/unispeak/Avatar";
import { TranscriptView } from "@/components/unispeak/TranscriptView";
import type { useUniSpeakSession } from "@/hooks/useUniSpeakSession";
import { formatClock, type Gender, type Section, type Variant } from "@/lib/unispeak";

interface LiveRoomProps {
  live: ReturnType<typeof useUniSpeakSession>;
  section: Section;
  variant: Variant;
  gender: Gender;
}

export function LiveRoom({ live, section, variant, gender }: LiveRoomProps) {
  const ending = live.status === "ending";
  const ring = Math.min(1, live.micLevel * 8); // speech RMS is ~0.02-0.15
  const name = live.persona?.name ?? "AI";
  const lowTime = live.secondsLeft < 60;
  const statusText = ending
    ? "Wrapping up…"
    : live.modelSpeaking
      ? `${name} is speaking…`
      : live.muted
        ? "You're muted"
        : "Your turn: speak any time";

  return (
    <div className="flex h-[calc(100dvh-9.5rem)] flex-col">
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
        >
          <span className={`h-1.5 w-1.5 rounded-full ${lowTime ? "bg-danger" : "bg-success"} animate-pulse`} />
          {formatClock(live.secondsLeft)}
        </span>
      </div>

      <div className="flex flex-col items-center pb-2 pt-1">
        <Avatar
          emotion={live.emotion}
          gender={gender}
          glasses={section.id !== "daily"}
          getLevel={live.getModelLevel}
          speaking={live.modelSpeaking}
          size={132}
        />
        <p className="mt-1 text-sm font-semibold text-content-primary">{name}</p>
        <p className="text-xs text-content-muted" aria-live="polite">
          {statusText}
        </p>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto rounded-2xl border border-border bg-surface-subtle p-3">
        <TranscriptView turns={live.transcript} aiName={name} follow />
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
          <Icon name="phone-off" size={16} /> {ending ? "Finishing…" : "Finish & get my score"}
        </Button>
      </div>
    </div>
  );
}
