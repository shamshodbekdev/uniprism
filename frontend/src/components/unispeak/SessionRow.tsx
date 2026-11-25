import { Link } from "react-router-dom";

import { Icon } from "@/components/icons";
import { ROUTES } from "@/lib/constants";
import {
  formatDuration,
  CEFR_MAX_POINTS,
  formatSessionDate,
  sectionById,
  toneFor,
  type SessionSummary,
} from "@/lib/unispeak";

/** Quality 0..1 of a stored headline score, for the badge colour. */
function scoreRatio(s: SessionSummary): number | null {
  if (s.score === null) return null;
  if (s.mode === "ielts") return s.score / 9;
  if (s.mode === "cefr") return s.score / CEFR_MAX_POINTS;
  return s.score / 100;
}

export function SessionRow({ session }: { session: SessionSummary }) {
  const section = sectionById(session.mode);
  const r = scoreRatio(session);
  const tone = r === null ? null : toneFor(r);
  return (
    <Link
      to={`${ROUTES.UNISPEAK_HISTORY}/${session.id}`}
      className="flex items-center gap-3 rounded-2xl border border-border bg-surface-elevated p-3 transition-colors hover:border-accent/40"
    >
      <span
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-white ${
          section?.gradient ?? "from-gray-400 to-gray-500"
        }`}
      >
        <Icon name={section?.icon ?? "mic"} size={18} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-sm font-semibold text-content-primary">{session.title}</span>
        <span className="block text-xs text-content-muted">
          {formatSessionDate(session.started_at)} · {formatDuration(session.duration_seconds)}
        </span>
      </span>
      {session.score_label && tone ? (
        <span className={`shrink-0 rounded-xl px-2.5 py-1 text-sm font-bold tabular-nums ${tone.soft} ${tone.text}`}>
          {session.score_label}
        </span>
      ) : (
        <span className="shrink-0 rounded-xl bg-surface-subtle px-2 py-1 text-[11px] font-semibold text-content-faint">
          No score
        </span>
      )}
    </Link>
  );
}
