import { useState, useEffect, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";
import {
  quizService,
  QuizCooldownError,
  type QuizQuestionPublic,
  type QuizLeaderboardEntry,
  type LeaderboardPeriod,
} from "@/services/quizService";

type QuizState = "boot" | "idle" | "loading" | "playing" | "result" | "error" | "cooldown";

interface QuizResult {
  selectedIndex: number;
  isCorrect: boolean;
  correctIndex: number;
  explanation: string;
  rewardGranted: number;
  isWinner: boolean;
  timedOut: boolean;
  elapsedMs: number;
}

const TIMEOUT_INDEX = -1;
const letter = (i: number) => String.fromCharCode(65 + i);
const fmtSeconds = (ms: number) => `${(ms / 1000).toFixed(2)}s`;

/** Re-renders every second and returns the current epoch ms. */
function useNow(active: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!active) return;
    setNow(Date.now());
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [active]);
  return now;
}

function splitDuration(totalSeconds: number) {
  const s = Math.max(0, Math.floor(totalSeconds));
  return { h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60), s: s % 60 };
}

export default function Quiz() {
  const [state, setState] = useState<QuizState>("boot");
  const [question, setQuestion] = useState<QuizQuestionPublic | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [deadline, setDeadline] = useState(0);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [nextAvailableAt, setNextAvailableAt] = useState<number | null>(null);
  const [leaderboardKey, setLeaderboardKey] = useState(0);

  const startTimeRef = useRef<number>(0);
  const submittedRef = useRef(false);
  const showToast = useToastStore((s) => s.show);
  const updateBalance = useUserStore((s) => s.updateBalance);

  const now = useNow(state === "playing" || state === "cooldown" || state === "result");
  const timeLeft = Math.max(0, Math.ceil((deadline - now) / 1000));
  const cooldownSeconds = nextAvailableAt ? Math.max(0, Math.ceil((nextAvailableAt - now) / 1000)) : 0;

  // Initial status: show the cooldown straight away if the user already played.
  useEffect(() => {
    let cancelled = false;
    quizService
      .getStatus()
      .then((st) => {
        if (cancelled) return;
        if (!st.can_play && st.next_available_at) {
          setNextAvailableAt(new Date(st.next_available_at).getTime());
          setState("cooldown");
        } else {
          setState("idle");
        }
      })
      .catch(() => !cancelled && setState("idle"));
    return () => {
      cancelled = true;
    };
  }, []);

  const startQuiz = useCallback(async () => {
    setState("loading");
    setErrorMsg(null);
    try {
      const q = await quizService.getDaily();
      setQuestion(q);
      setSelected(null);
      setResult(null);
      submittedRef.current = false;
      startTimeRef.current = Date.now() - (q.seconds_total - q.seconds_remaining) * 1000;
      setDeadline(Date.now() + q.seconds_remaining * 1000);
      setState("playing");
    } catch (err) {
      if (err instanceof QuizCooldownError) {
        setNextAvailableAt(new Date(err.cooldown.next_available_at).getTime());
        setState("cooldown");
        return;
      }
      setErrorMsg(err instanceof Error ? err.message : "Failed to load quiz");
      setState("error");
    }
  }, []);

  const submitAnswer = useCallback(
    async (index: number) => {
      if (!question || submittedRef.current) return;
      submittedRef.current = true;
      setSelected(index);
      setSubmitting(true);
      try {
        const res = await quizService.submit({
          question_id: question.id,
          selected_index: index,
          elapsed_ms: Date.now() - startTimeRef.current,
        });
        setResult({
          selectedIndex: index,
          isCorrect: res.is_correct,
          correctIndex: res.correct_index,
          explanation: res.explanation,
          rewardGranted: res.reward_granted,
          isWinner: res.is_winner,
          timedOut: res.timed_out,
          elapsedMs: res.elapsed_ms,
        });
        setNextAvailableAt(new Date(res.next_available_at).getTime());
        setLeaderboardKey((k) => k + 1);
        if (res.reward_granted > 0) {
          updateBalance(res.reward_granted);
          showToast({
            type: "success",
            title: `+${res.reward_granted} coins!`,
            message: "You were first to answer correctly.",
          });
        }
      } catch (err) {
        if (err instanceof QuizCooldownError) {
          setNextAvailableAt(new Date(err.cooldown.next_available_at).getTime());
          setState("cooldown");
          return;
        }
        const msg = err instanceof Error ? err.message : "Submit failed";
        showToast({ type: "error", title: "Error", message: msg });
        setErrorMsg(msg);
        setState("error");
      } finally {
        setSubmitting(false);
      }
    },
    [question, showToast, updateBalance],
  );

  // Time's up → submit as "no answer" (never as option A).
  useEffect(() => {
    if (state === "playing" && timeLeft <= 0 && !submittedRef.current) {
      submitAnswer(TIMEOUT_INDEX);
    }
  }, [state, timeLeft, submitAnswer]);

  const answered = result !== null;

  // ------------------------------------------------------------------ views

  if (state === "boot" || state === "loading") {
    return (
      <Card>
        <div className="flex flex-col items-center gap-4 py-20">
          <div className="h-12 w-12 animate-spin rounded-full border-4 border-accent border-t-transparent" />
          <p className="text-sm font-medium text-content-muted">Loading quiz...</p>
        </div>
      </Card>
    );
  }

  if (state === "idle") {
    return (
      <div className="space-y-5 pb-6">
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          <Card variant="glow" className="relative overflow-hidden">
            <div className="absolute -right-12 -top-12 h-48 w-48 rounded-full bg-accent/15 blur-3xl" />
            <div className="absolute -left-8 -bottom-8 h-32 w-32 rounded-full bg-gold/15 blur-3xl" />
            <div className="relative flex flex-col items-center text-center py-6">
              <motion.div
                animate={{ rotate: [0, -5, 5, -5, 0] }}
                transition={{ duration: 2, repeat: Infinity, repeatDelay: 4 }}
                className="flex h-24 w-24 items-center justify-center rounded-[28px] bg-gradient-to-br from-accent to-gold text-white shadow-xl shadow-accent/30"
              >
                <Icon name="quiz" size={48} strokeWidth={1.5} />
              </motion.div>
              <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-content-primary">Flash Quiz</h1>
              <p className="mt-2 max-w-xs text-sm text-content-muted leading-relaxed">
                Answer fast. The first correct answer wins
                <br />
                <span className="inline-flex items-center gap-1 mt-1 font-bold text-gold">
                  <Icon name="coin" size={14} /> +2 coins
                </span>
              </p>
            </div>
          </Card>
        </motion.div>

        <Card>
          <h2 className="text-xs font-bold uppercase tracking-wider text-content-muted">How it works</h2>
          <ul className="mt-3 space-y-3">
            {[
              { icon: "sparkles", text: "One random SAT question per day: Math or Reading & Writing.", color: "text-accent" },
              { icon: "clock", text: "You have 60 seconds. Once opened, the question counts as today's play.", color: "text-warning" },
              { icon: "coin", text: "The first person ever to answer it correctly wins +2 coins.", color: "text-gold" },
              { icon: "check", text: "See the correct answer and explanation instantly.", color: "text-success" },
            ].map((item, i) => (
              <li key={i} className="flex items-start gap-3">
                <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-subtle ${item.color}`}>
                  <Icon name={item.icon as "sparkles"} size={16} />
                </div>
                <p className="pt-1 text-sm text-content-primary/90">{item.text}</p>
              </li>
            ))}
          </ul>
        </Card>

        <Button fullWidth onClick={startQuiz} className="h-14 text-base font-bold">
          <Icon name="play" size={20} />
          Start Now
        </Button>

        <Leaderboard refreshKey={leaderboardKey} />
      </div>
    );
  }

  if (state === "cooldown") {
    const ready = cooldownSeconds <= 0;
    return (
      <div className="space-y-4 pb-6">
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}>
          <Card variant="glow" className="relative overflow-hidden text-center">
            <div className="absolute -right-12 -top-12 h-48 w-48 rounded-full bg-accent/15 blur-3xl" />
            <div className="relative py-8">
              <motion.div
                animate={{ rotate: [0, -5, 5, -5, 0] }}
                transition={{ duration: 3, repeat: Infinity, repeatDelay: 2 }}
                className="mx-auto flex h-24 w-24 items-center justify-center rounded-[28px] bg-gradient-to-br from-accent to-gold text-white shadow-xl shadow-accent/30"
              >
                <Icon name={ready ? "play" : "clock"} size={44} strokeWidth={1.5} />
              </motion.div>
              <h2 className="mt-5 text-2xl font-extrabold text-content-primary">
                {ready ? "New question ready!" : "Come back tomorrow"}
              </h2>
              <p className="mt-2 max-w-xs mx-auto text-sm text-content-muted leading-relaxed">
                {ready
                  ? "Your cooldown is over. Ready for today's question?"
                  : "You've played today. A new question unlocks 24 hours after your last attempt."}
              </p>
              {!ready && <CountdownDisplay seconds={cooldownSeconds} />}
              {!ready && nextAvailableAt && (
                <p className="mt-4 text-xs text-content-muted">
                  Next question at{" "}
                  <span className="font-semibold text-content-primary">
                    {new Date(nextAvailableAt).toLocaleString([], {
                      weekday: "short",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </p>
              )}
            </div>
          </Card>
        </motion.div>
        {ready && (
          <Button fullWidth onClick={startQuiz} className="h-14 text-base font-bold">
            <Icon name="play" size={20} />
            Start Now
          </Button>
        )}
        <Leaderboard refreshKey={leaderboardKey} />
      </div>
    );
  }

  if (state === "error") {
    return (
      <Card>
        <div className="flex flex-col items-center gap-3 py-12 text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-warning-soft">
            <Icon name="warning" size={32} className="text-warning" />
          </div>
          <p className="text-base font-bold text-content-primary">Quiz unavailable</p>
          <p className="max-w-xs text-xs text-content-muted">{errorMsg}</p>
          <Button onClick={() => setState("idle")} className="mt-3">
            Back
          </Button>
        </div>
      </Card>
    );
  }

  if (state === "playing" && question) {
    const total = question.seconds_total || 60;
    const progress = answered ? 0 : (timeLeft / total) * 100;
    const isUrgent = !answered && timeLeft <= 10;

    return (
      <div className="space-y-4 pb-6">
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between">
            <span
              className={`rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-wider ${
                question.category === "Math" ? "bg-accent-soft text-accent" : "bg-success-soft text-success"
              }`}
            >
              {question.category === "Math" ? "Math" : "R&W"}
            </span>
            <div className="flex items-center gap-1.5">
              <Icon name="clock" size={16} className={isUrgent ? "text-danger" : "text-content-muted"} />
              <span className={`text-base font-bold tabular-nums ${isUrgent ? "text-danger" : "text-content-primary"}`}>
                {answered ? fmtSeconds(result.elapsedMs) : `${timeLeft}s`}
              </span>
            </div>
          </div>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-surface-subtle">
            <motion.div
              className={`h-full rounded-full ${isUrgent ? "bg-danger" : "bg-gradient-to-r from-accent to-gold"}`}
              initial={false}
              animate={{ width: `${progress}%` }}
              transition={{ duration: 0.5, ease: "linear" }}
            />
          </div>
        </Card>

        <Card>
          <p className="whitespace-pre-line text-base font-semibold leading-relaxed text-content-primary">
            {question.question}
          </p>
        </Card>

        <div className="space-y-2.5">
          {question.options.map((opt, i) => (
            <OptionButton
              key={i}
              index={i}
              text={opt}
              selected={selected === i}
              correct={answered && result.correctIndex === i}
              wrong={answered && selected === i && result.correctIndex !== i}
              dimmed={answered && result.correctIndex !== i && selected !== i}
              disabled={submittedRef.current || submitting || answered}
              onClick={() => submitAnswer(i)}
            />
          ))}
        </div>

        {submitting && (
          <p className="text-center text-xs font-medium text-content-muted">Checking your answer…</p>
        )}

        <AnimatePresence>
          {answered && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="space-y-4"
            >
              <VerdictBanner result={result} />
              <Card>
                <div className="mb-2 flex items-center gap-2">
                  <Icon name="info" size={16} className="text-accent" />
                  <p className="text-xs font-bold uppercase tracking-wider text-content-muted">Explanation</p>
                </div>
                <p className="text-sm leading-relaxed text-content-primary/90">{result.explanation}</p>
              </Card>
              <Button fullWidth onClick={() => setState("result")}>
                See Results
                <Icon name="arrow-right" size={16} />
              </Button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    );
  }

  if (state === "result" && result && question) {
    const isWin = result.rewardGranted > 0;
    const ready = cooldownSeconds <= 0;
    const title = isWin
      ? "You won! 🎉"
      : result.isCorrect
      ? "Correct!"
      : result.timedOut
      ? "Time's up"
      : "Not quite";
    const subtitle = isWin
      ? `First correct answer. +${result.rewardGranted} coins added to your balance!`
      : result.isCorrect
      ? "Correct, but someone answered this question correctly before you."
      : result.timedOut
      ? "The timer ran out before an answer was submitted."
      : "Here's the right answer. Keep practicing!";

    return (
      <div className="space-y-4 pb-6">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ type: "spring", stiffness: 200 }}
        >
          <Card variant={isWin ? "glow" : "default"} className="relative overflow-hidden text-center">
            {isWin && <div className="absolute inset-0 bg-gradient-to-br from-gold/10 via-transparent to-accent/10" />}
            <div className="relative py-8">
              <motion.div
                initial={{ scale: 0, rotate: -180 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ type: "spring", stiffness: 200, delay: 0.1 }}
                className={`mx-auto flex h-24 w-24 items-center justify-center rounded-[28px] ${
                  isWin
                    ? "bg-gradient-to-br from-gold to-accent text-white shadow-xl shadow-gold/30"
                    : result.isCorrect
                    ? "bg-success-soft text-success"
                    : "bg-surface-subtle text-content-muted"
                }`}
              >
                <Icon
                  name={isWin ? "sparkles" : result.isCorrect ? "check" : result.timedOut ? "clock" : "target"}
                  size={44}
                  strokeWidth={result.isCorrect ? 3 : 1.5}
                />
              </motion.div>
              <h2 className="mt-5 text-2xl font-extrabold text-content-primary">{title}</h2>
              <p className="mt-2 max-w-xs mx-auto text-sm text-content-muted leading-relaxed">{subtitle}</p>
              {result.isCorrect && (
                <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-surface-subtle px-3 py-1 text-xs font-bold text-content-primary">
                  <Icon name="clock" size={12} /> {fmtSeconds(result.elapsedMs)}
                </p>
              )}
            </div>
          </Card>
        </motion.div>

        <Card>
          <p className="text-xs font-bold uppercase tracking-wider text-content-muted">Correct answer</p>
          <AnswerRow
            index={result.correctIndex}
            text={question.options[result.correctIndex]}
            tone="success"
          />
          {!result.isCorrect && result.selectedIndex >= 0 && (
            <>
              <p className="mt-4 text-xs font-bold uppercase tracking-wider text-content-muted">Your answer</p>
              <AnswerRow index={result.selectedIndex} text={question.options[result.selectedIndex]} tone="danger" />
            </>
          )}
          <p className="mt-4 text-sm leading-relaxed text-content-primary/90">{result.explanation}</p>
        </Card>

        <div>
          <Button fullWidth onClick={startQuiz} disabled={!ready} className="h-12">
            <Icon name={ready ? "play" : "clock"} size={16} />
            Play Again
          </Button>
          {!ready && (
            <p className="mt-2 text-center text-xs text-content-muted">
              Next question in{" "}
              <span className="font-bold tabular-nums text-content-primary">
                {(() => {
                  const d = splitDuration(cooldownSeconds);
                  return `${d.h}h ${String(d.m).padStart(2, "0")}m ${String(d.s).padStart(2, "0")}s`;
                })()}
              </span>
            </p>
          )}
        </div>

        <Leaderboard refreshKey={leaderboardKey} />
      </div>
    );
  }

  return null;
}

// ---------------------------------------------------------------- pieces

function OptionButton(props: {
  index: number;
  text: string;
  selected: boolean;
  correct: boolean;
  wrong: boolean;
  dimmed: boolean;
  disabled: boolean;
  onClick: () => void;
}) {
  const { index, text, selected, correct, wrong, dimmed, disabled, onClick } = props;
  return (
    <motion.button
      type="button"
      disabled={disabled}
      onClick={onClick}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: dimmed ? 0.55 : 1, y: 0, scale: correct ? [1, 1.02, 1] : 1 }}
      transition={{ delay: correct ? 0 : index * 0.04 }}
      whileTap={disabled ? undefined : { scale: 0.98 }}
      className={`flex w-full items-center gap-3 rounded-2xl border-2 p-4 text-left transition-colors ${
        correct
          ? "border-success bg-success-soft shadow-sm"
          : wrong
          ? "border-danger bg-danger-soft"
          : selected
          ? "border-accent bg-accent-soft"
          : "border-border bg-surface-elevated hover:border-accent/50 hover:shadow-sm"
      }`}
    >
      <span
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
          correct
            ? "bg-success text-white"
            : wrong
            ? "bg-danger text-white"
            : selected
            ? "bg-accent text-white"
            : "bg-surface-subtle text-content-muted"
        }`}
      >
        {correct ? (
          <Icon name="check" size={16} strokeWidth={3} />
        ) : wrong ? (
          <Icon name="close" size={16} strokeWidth={3} />
        ) : (
          letter(index)
        )}
      </span>
      <span className="flex-1 text-sm font-medium text-content-primary">{text}</span>
      {correct && (
        <span className="shrink-0 text-[10px] font-bold uppercase tracking-wider text-success">Correct</span>
      )}
    </motion.button>
  );
}

function VerdictBanner({ result }: { result: QuizResult }) {
  const tone = result.isCorrect ? "success" : "danger";
  const text = result.rewardGranted > 0
    ? `Correct! +${result.rewardGranted} coins, you were first.`
    : result.isCorrect
    ? "Correct, but someone got this question first."
    : result.timedOut
    ? `Time's up! The answer was ${letter(result.correctIndex)}.`
    : `Not quite. The correct answer is ${letter(result.correctIndex)}.`;
  return (
    <motion.div
      initial={{ scale: 0.9, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`flex items-center gap-2 rounded-2xl p-3 ${
        result.rewardGranted > 0 ? "bg-gold-soft text-gold" : tone === "success" ? "bg-success-soft text-success" : "bg-danger-soft text-danger"
      }`}
    >
      <Icon name={result.rewardGranted > 0 ? "coin" : result.isCorrect ? "check" : "close"} size={18} strokeWidth={2.5} />
      <p className="text-sm font-bold">{text}</p>
    </motion.div>
  );
}

function AnswerRow({ index, text, tone }: { index: number; text: string; tone: "success" | "danger" }) {
  const cls = tone === "success" ? "border-success bg-success-soft" : "border-danger bg-danger-soft";
  const badge = tone === "success" ? "bg-success" : "bg-danger";
  return (
    <div className={`mt-2 flex items-center gap-3 rounded-2xl border-2 p-3 ${cls}`}>
      <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold text-white ${badge}`}>
        {letter(index)}
      </span>
      <span className="text-sm font-medium text-content-primary">{text}</span>
    </div>
  );
}

function CountdownDisplay({ seconds }: { seconds: number }) {
  const { h, m, s } = splitDuration(seconds);
  const unit = (v: number, u: string) => (
    <>
      <span className="text-4xl font-extrabold tabular-nums text-accent">{String(v).padStart(2, "0")}</span>
      <span className="text-sm font-bold text-content-muted">{u}</span>
    </>
  );
  return (
    <div className="mt-6 inline-flex items-center gap-2 rounded-2xl bg-surface-subtle px-6 py-4">
      {unit(h, "h")}
      {unit(m, "m")}
      {unit(s, "s")}
    </div>
  );
}

function Leaderboard({ refreshKey }: { refreshKey: number }) {
  const [period, setPeriod] = useState<LeaderboardPeriod>("today");
  const [entries, setEntries] = useState<QuizLeaderboardEntry[] | null>(null);
  const [failed, setFailed] = useState(false);
  const me = useUserStore((s) => s.user?.telegram_id);

  useEffect(() => {
    let cancelled = false;
    setEntries(null);
    setFailed(false);
    quizService
      .getLeaderboard(period, 10)
      .then((r) => !cancelled && setEntries(r.entries))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, [period, refreshKey]);

  const medal = ["bg-gold text-white", "bg-border-strong text-content-primary", "bg-warning text-white"];

  return (
    <Card>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Icon name="star" size={16} className="text-gold" />
          <h2 className="text-xs font-bold uppercase tracking-wider text-content-muted">Leaderboard</h2>
        </div>
        <div className="flex rounded-full bg-surface-subtle p-0.5">
          {(["today", "all"] as const).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setPeriod(p)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition-colors ${
                period === p ? "bg-surface-elevated text-content-primary shadow-sm" : "text-content-muted"
              }`}
            >
              {p === "today" ? "Today" : "All time"}
            </button>
          ))}
        </div>
      </div>
      <p className="mt-1 text-[11px] text-content-muted">Fastest correct answers, best time per player</p>

      <div className="mt-3 space-y-1.5">
        {entries === null && !failed &&
          Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="h-12 animate-pulse rounded-xl bg-surface-subtle" />
          ))}
        {failed && <p className="py-6 text-center text-xs text-content-muted">Couldn't load the leaderboard.</p>}
        {entries?.length === 0 && (
          <p className="py-6 text-center text-xs text-content-muted">
            {period === "today" ? "No correct answers yet today. Be the first!" : "No correct answers yet."}
          </p>
        )}
        {entries?.map((e) => {
          const name = e.full_name || (e.username ? `@${e.username}` : "Student");
          const isMe = e.telegram_id === me;
          return (
            <div
              key={`${e.telegram_id}-${e.rank}`}
              className={`flex items-center gap-3 rounded-xl px-2.5 py-2 ${isMe ? "bg-accent-soft" : ""}`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-extrabold ${
                  medal[e.rank - 1] ?? "bg-surface-subtle text-content-muted"
                }`}
              >
                {e.rank}
              </span>
              {e.photo_url ? (
                <img src={e.photo_url} alt="" className="h-8 w-8 shrink-0 rounded-full object-cover" />
              ) : (
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent to-gold text-xs font-bold text-white">
                  {name.replace("@", "").charAt(0).toUpperCase()}
                </span>
              )}
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-content-primary">
                  {name}
                  {isMe && <span className="ml-1 text-xs font-bold text-accent">(you)</span>}
                </p>
                {e.category && (
                  <p className="text-[10px] font-medium text-content-muted">
                    {e.category === "Math" ? "Math" : "Reading & Writing"}
                  </p>
                )}
              </div>
              {e.reward_granted > 0 && (
                <span className="inline-flex items-center gap-0.5 text-[11px] font-bold text-gold">
                  <Icon name="coin" size={12} />+{e.reward_granted}
                </span>
              )}
              <span className="shrink-0 text-sm font-bold tabular-nums text-content-primary">
                {fmtSeconds(e.elapsed_ms)}
              </span>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
