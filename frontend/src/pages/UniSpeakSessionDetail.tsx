import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { Icon } from "@/components/icons";
import { EvaluationReport } from "@/components/unispeak/EvaluationReport";
import { TranscriptView } from "@/components/unispeak/TranscriptView";
import { ROUTES } from "@/lib/constants";
import {
  formatDuration,
  formatSessionDate,
  sectionById,
  type SessionDetail,
} from "@/lib/unispeak";
import { apiErrorMessage, unispeakService } from "@/services/unispeak";

export default function UniSpeakSessionDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [missing, setMissing] = useState(false);
  const [scoring, setScoring] = useState(false);
  const [scoreError, setScoreError] = useState<string | null>(null);

  useEffect(() => {
    const sessionId = Number(id);
    if (!Number.isInteger(sessionId)) {
      setMissing(true);
      return;
    }
    unispeakService
      .session(sessionId)
      .then(setSession)
      .catch(() => setMissing(true));
  }, [id]);

  const score = async () => {
    if (!session) return;
    setScoring(true);
    setScoreError(null);
    try {
      setSession(await unispeakService.evaluate(session.id));
    } catch (err) {
      setScoreError(apiErrorMessage(err, "Scoring failed. Please try again in a minute."));
    } finally {
      setScoring(false);
    }
  };

  if (missing) {
    return (
      <EmptyState
        icon="search"
        title="Session not found"
        action={<Button onClick={() => navigate(ROUTES.UNISPEAK_HISTORY)}>Back to history</Button>}
      />
    );
  }
  if (!session) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-20 w-full rounded-2xl" />
        <Skeleton className="h-56 w-full rounded-2xl" />
        <Skeleton className="h-32 w-full rounded-2xl" />
      </div>
    );
  }

  const section = sectionById(session.mode);
  const school = [session.university, session.major].filter(Boolean).join(" · ");
  return (
    <div className="space-y-4 pb-6">
      <Card className="flex items-center gap-3">
        <span
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br text-white ${
            section?.gradient ?? "from-gray-400 to-gray-500"
          }`}
        >
          <Icon name={section?.icon ?? "mic"} size={20} />
        </span>
        <div className="min-w-0">
          <h1 className="truncate text-sm font-semibold text-content-primary">{session.title}</h1>
          <p className="text-xs text-content-muted">
            {formatSessionDate(session.started_at)} · {formatDuration(session.duration_seconds)} · with{" "}
            {session.persona_name}
          </p>
          {school && <p className="truncate text-xs text-content-faint">{school}</p>}
        </div>
      </Card>

      {session.evaluation ? (
        <EvaluationReport evaluation={session.evaluation} />
      ) : !session.scorable ? (
        <Card variant="glow" className="py-6 text-center">
          <Icon name="info" size={28} className="mx-auto text-accent" />
          <h2 className="mt-2 text-base font-bold text-content-primary">Too short to score</h2>
          <p className="mx-auto mt-1 max-w-xs text-sm text-content-muted">
            {session.user_words === 0
              ? "The AI didn't hear any of your answers in this session."
              : `The AI heard only ${session.user_words} of your words. Give a few full answers and you'll get a detailed score.`}
            {!session.counted && " It didn't use up one of your daily sessions."}
          </p>
        </Card>
      ) : (
        <Card variant="glow" className="py-6 text-center">
          <Icon name="sparkles" size={28} className="mx-auto text-accent" />
          <h2 className="mt-2 text-base font-bold text-content-primary">No score yet</h2>
          <p className="mx-auto mt-1 max-w-xs text-sm text-content-muted">
            Get your detailed score and feedback for this session from its transcript.
          </p>
          <Button className="mt-4" onClick={() => void score()} isLoading={scoring}>
            {scoring ? "Scoring…" : "Get my score"}
          </Button>
          {scoreError && <p className="mt-3 text-xs text-danger">{scoreError}</p>}
        </Card>
      )}

      <Card>
        <h3 className="mb-3 text-sm font-semibold text-content-primary">Transcript</h3>
        <TranscriptView
          turns={session.transcript}
          aiName={session.persona_name}
          emptyText="Nothing was said in this session."
        />
      </Card>

      {section && (
        <Button fullWidth onClick={() => navigate(`${ROUTES.UNISPEAK}/${section.id}`)}>
          <Icon name="mic" size={16} /> Practice {section.title} again
        </Button>
      )}
    </div>
  );
}
