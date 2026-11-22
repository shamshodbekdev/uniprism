import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { SessionRow } from "@/components/unispeak/SessionRow";
import { ROUTES } from "@/lib/constants";
import { SECTIONS, type SectionId, type SessionSummary } from "@/lib/unispeak";
import { unispeakService } from "@/services/unispeak";

export default function UniSpeakHistory() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<SectionId | "all">("all");
  const [sessions, setSessions] = useState<SessionSummary[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setSessions(null);
    setFailed(false);
    unispeakService
      .sessions({ limit: 50, mode: mode === "all" ? undefined : mode })
      .then((rows) => !cancelled && setSessions(rows))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, [mode]);

  const chips: { id: SectionId | "all"; label: string }[] = [
    { id: "all", label: "All" },
    ...SECTIONS.map((s) => ({ id: s.id, label: s.title.replace(" Speaking", "").replace(" Interview", "") })),
  ];

  return (
    <div className="space-y-4 pb-6">
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1" role="tablist" aria-label="Filter by section">
        {chips.map((c) => (
          <button
            key={c.id}
            type="button"
            role="tab"
            aria-selected={mode === c.id}
            onClick={() => setMode(c.id)}
            className={`shrink-0 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors ${
              mode === c.id
                ? "border-accent bg-accent text-white"
                : "border-border bg-surface-elevated text-content-muted hover:text-content-primary"
            }`}
          >
            {c.label}
          </button>
        ))}
      </div>

      {failed ? (
        <EmptyState icon="warning" title="Couldn't load your history" description="Check your connection and try again." />
      ) : sessions === null ? (
        <div className="space-y-2">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-full rounded-2xl" />
          ))}
        </div>
      ) : sessions.length === 0 ? (
        <EmptyState
          icon="history"
          title="No sessions yet"
          description="Finish a UniSpeak session and your transcript and score will be saved here."
          action={<Button onClick={() => navigate(ROUTES.UNISPEAK)}>Start speaking</Button>}
        />
      ) : (
        <div className="space-y-2">
          {sessions.map((s) => (
            <SessionRow key={s.id} session={s} />
          ))}
        </div>
      )}
    </div>
  );
}
