import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";
import { quizService, type QuizQuestionPublic } from "@/services/quizService";

type QuizState = "idle" | "loading" | "playing" | "result" | "error";

interface QuizResult {
  isCorrect: boolean;
  correctIndex: number;
  explanation: string;
  rewardGranted: number;
  isWinner: boolean;
}

export default function Quiz() {
  const [state, setState] = useState<QuizState>("idle");
  const [question, setQuestion] = useState<QuizQuestionPublic | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [showExplanation, setShowExplanation] = useState(false);
  const [timeLeft, setTimeLeft] = useState(60);
  const [totalTime, setTotalTime] = useState(60);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const startTimeRef = useRef<number>(0);
  const showToast = useToastStore((s) => s.show);
  const updateBalance = useUserStore((s) => s.updateBalance);

  useEffect(() => {
    if (state !== "playing" || showExplanation) return;
    if (timeLeft <= 0) {
      if (selected === null && question) submitAnswer(0);
      return;
    }
    const t = setTimeout(() => setTimeLeft((s) => s - 1), 1000);
    return () => clearTimeout(t);
    // eslint-disable-next-line
  }, [state, timeLeft, showExplanation]);

  const startQuiz = async () => {
    setState("loading");
    setErrorMsg(null);
    try {
      const q = await quizService.getDaily();
      setQuestion(q);
      setSelected(null);
      setShowExplanation(false);
      setResult(null);
      setTimeLeft(q.seconds_remaining);
      setTotalTime(q.seconds_total);
      startTimeRef.current = Date.now();
      setState("playing");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load quiz";
      setErrorMsg(msg);
      setState("error");
    }
  };

  const submitAnswer = async (index: number) => {
    if (!question) return;
    const elapsed = Date.now() - startTimeRef.current;
    try {
      setShowExplanation(true);
      setSelected(index);
      const res = await quizService.submit({
        question_id: question.id,
        selected_index: index,
        elapsed_ms: elapsed,
      });
      setResult({
        isCorrect: res.is_correct,
        correctIndex: res.correct_index,
        explanation: res.explanation,
        rewardGranted: res.reward_granted,
        isWinner: res.is_winner,
      });
      if (res.reward_granted > 0) {
        updateBalance(res.reward_granted);
        showToast({
          type: "success",
          title: `+${res.reward_granted} coins!`,
          message: "You won the Flash Quiz.",
        });
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Submit failed";
      if (msg.includes("already answered")) {
        showToast({ type: "info", title: "Already answered", message: "Moving to next question..." });
        await startQuiz();
      } else {
        showToast({ type: "error", title: "Error", message: msg });
        setErrorMsg(msg);
        setState("error");
      }
    }
  };

  const finishQuiz = () => setState("result");

  // IDLE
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
              <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-content-primary">
                Flash Quiz
              </h1>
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
          <h2 className="text-xs font-bold uppercase tracking-wider text-content-muted">
            How it works
          </h2>
          <ul className="mt-3 space-y-3">
            {[
              { icon: "sparkles", text: "A new SAT question drops randomly.", color: "text-accent" },
              { icon: "clock", text: "You have 60 seconds to answer.", color: "text-warning" },
              { icon: "coin", text: "First correct answer wins +2 coins.", color: "text-gold" },
              { icon: "check", text: "Learn instantly with explanations.", color: "text-success" },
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
      </div>
    );
  }

  // LOADING
  if (state === "loading") {
    return (
      <Card>
        <div className="flex flex-col items-center gap-4 py-20">
          <div className="h-12 w-12 animate-spin rounded-full border-4 border-accent border-t-transparent" />
          <p className="text-sm font-medium text-content-muted">Loading quiz...</p>
        </div>
      </Card>
    );
  }

  // ERROR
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

  // PLAYING
  if (state === "playing" && question) {
    const progress = (timeLeft / totalTime) * 100;
    const isUrgent = timeLeft <= 10;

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
                {timeLeft}s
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
          {question.options.map((opt, i) => {
            const isSelected = selected === i;
            const isCorrect = showExplanation && result?.correctIndex === i;
            const isWrong = showExplanation && isSelected && result?.correctIndex !== i;

            return (
              <motion.button
                key={i}
                type="button"
                disabled={showExplanation}
                onClick={() => submitAnswer(i)}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.04 }}
                whileTap={{ scale: 0.98 }}
                className={`flex w-full items-center gap-3 rounded-2xl border-2 p-4 text-left transition-all ${
                  isCorrect
                    ? "border-success bg-success-soft shadow-sm"
                    : isWrong
                    ? "border-danger bg-danger-soft"
                    : isSelected
                    ? "border-accent bg-accent-soft"
                    : "border-border bg-surface-elevated hover:border-accent/50 hover:shadow-sm"
                }`}
              >
                <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                  isCorrect ? "bg-success text-white"
                  : isWrong ? "bg-danger text-white"
                  : isSelected ? "bg-accent text-white"
                  : "bg-surface-subtle text-content-muted"
                }`}>
                  {isCorrect ? <Icon name="check" size={16} strokeWidth={3} />
                    : isWrong ? <Icon name="close" size={16} strokeWidth={3} />
                    : String.fromCharCode(65 + i)}
                </span>
                <span className="text-sm font-medium text-content-primary">{opt}</span>
              </motion.button>
            );
          })}
        </div>

        <AnimatePresence>
          {showExplanation && result && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
            >
              <Card>
                <div className="mb-2 flex items-center gap-2">
                  <Icon name="info" size={16} className="text-accent" />
                  <p className="text-xs font-bold uppercase tracking-wider text-content-muted">Explanation</p>
                </div>
                <p className="text-sm leading-relaxed text-content-primary/90">{result.explanation}</p>
                {result.rewardGranted > 0 && (
                  <motion.div
                    initial={{ scale: 0.8, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    className="mt-3 flex items-center gap-2 rounded-xl bg-gold-soft p-3"
                  >
                    <Icon name="coin" size={20} className="text-gold" />
                    <p className="text-sm font-bold text-gold">+{result.rewardGranted} coins earned!</p>
                  </motion.div>
                )}
              </Card>
            </motion.div>
          )}
        </AnimatePresence>

        {showExplanation && (
          <Button fullWidth onClick={finishQuiz}>
            See Results
            <Icon name="arrow-right" size={16} />
          </Button>
        )}
      </div>
    );
  }

  // RESULT
  if (state === "result" && result) {
    const isWin = result.rewardGranted > 0;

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
                <Icon name={isWin ? "sparkles" : result.isCorrect ? "check" : "target"} size={44} strokeWidth={result.isCorrect ? 3 : 1.5} />
              </motion.div>
              <h2 className="mt-5 text-2xl font-extrabold text-content-primary">
                {isWin ? "You won! 🎉" : result.isCorrect ? "Correct!" : "Not quite"}
              </h2>
              <p className="mt-2 max-w-xs mx-auto text-sm text-content-muted leading-relaxed">
                {isWin
                  ? `You were the fastest. +${result.rewardGranted} coins added to your balance!`
                  : result.isCorrect
                  ? "Correct answer — but someone was faster this time."
                  : "Better luck next time. Keep practicing!"}
              </p>
            </div>
          </Card>
        </motion.div>

        <Button fullWidth onClick={() => { setState("idle"); setResult(null); }}>
          <Icon name="arrow-left" size={16} />
          Play Again
        </Button>
      </div>
    );
  }

  return null;
}