import { useState, useEffect, useRef, useCallback } from "react";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";

type Stage = "setup" | "interview" | "evaluating" | "result";

interface InterviewResult {
  overall_score: number;
  dimensions: {
    content: number;
    structure: number;
    authenticity: number;
    impact: number;
  };
  strengths: string[];
  improvements: string[];
}

export default function Interview() {
  const updateBalance = useUserStore((s) => s.updateBalance);
  const showToast = useToastStore((s) => s.show);

  const [stage, setStage] = useState<Stage>("setup");
  const [university, setUniversity] = useState("MIT");
  const [major, setMajor] = useState("Computer Science");
  const [questions, setQuestions] = useState<string[]>([]);
  const [currentQIndex, setCurrentQIndex] = useState(0);
  const [answers, setAnswers] = useState<string[]>([]);
  const [timeLeft, setTimeLeft] = useState(60);
  const [isRecording, setIsRecording] = useState(false);
  const [result, setResult] = useState<InterviewResult | null>(null);
  
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  const startInterview = async () => {
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/v1/interview/generate`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ university, major })
      });
      const data = await res.json();
      if (data.questions && data.questions.length > 0) {
        setQuestions(data.questions);
        setAnswers(new Array(data.questions.length).fill(""));
        setCurrentQIndex(0);
        setTimeLeft(60);
        setStage("interview");
      } else {
        showToast({ type: "error", title: "Error", message: "Could not generate questions." });
      }
    } catch {
      showToast({ type: "error", title: "Error", message: "Network error." });
    }
  };

  const finishInterview = useCallback(async () => {
    if (timerRef.current) clearInterval(timerRef.current);
    setStage("evaluating");
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/v1/interview/evaluate-full`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ questions, answers })
      });
      const data = await res.json();
      setResult(data);
      updateBalance(-10);
      setStage("result");
    } catch {
      showToast({ type: "error", title: "Error", message: "Evaluation failed." });
      setStage("setup");
    }
  }, [questions, answers, updateBalance, showToast]);

  const nextQuestion = useCallback(() => {
    if (currentQIndex < questions.length - 1) {
      setCurrentQIndex((prev) => prev + 1);
      setTimeLeft(60);
    } else {
      finishInterview();
    }
  }, [currentQIndex, questions.length, finishInterview]);

  useEffect(() => {
    if (stage === "interview" && timeLeft > 0) {
      timerRef.current = setInterval(() => {
        setTimeLeft((prev) => {
          if (prev <= 1) {
            clearInterval(timerRef.current!);
            nextQuestion();
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [stage, timeLeft, nextQuestion]);

  const toggleRecording = async () => {
    if (isRecording && mediaRecorder) {
      mediaRecorder.stop();
      setIsRecording(false);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        stream.getTracks().forEach(track => track.stop());

        showToast({ type: "info", title: "Processing", message: "Transcribing your voice..." });

        try {
          const formData = new FormData();
          formData.append("file", audioBlob, "recording.webm");

          const res = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/api/v1/interview/transcribe`, {
            method: "POST",
            body: formData,
          });

          if (!res.ok) throw new Error("Transcription failed");
          
          const data = await res.json();
          
          setAnswers((prev) => {
            const newAns = [...prev];
            newAns[currentQIndex] = (newAns[currentQIndex] || "") + " " + data.text;
            return newAns;
          });
          showToast({ type: "success", title: "Transcribed!", message: "Your voice was added to the answer." });
        } catch {
          showToast({ type: "error", title: "Error", message: "Could not transcribe audio." });
        }
      };

      recorder.start();
      setMediaRecorder(recorder);
      setIsRecording(true);
    } catch {
      showToast({ type: "error", title: "Permission Denied", message: "Please allow microphone access." });
    }
  };

  if (stage === "setup") {
    return (
      <div className="space-y-4">
        <Card>
          <h1 className="text-base font-semibold text-content-primary">Admissions Interview Simulator</h1>
          <p className="text-xs text-content-muted mt-1">Experience a real university interview with AI.</p>
          <label className="text-sm font-medium text-content-primary mt-4 block">Target University</label>
          <input value={university} onChange={(e) => setUniversity(e.target.value)} className="input-base mt-1" />
          <label className="text-sm font-medium text-content-primary mt-3 block">Intended Major</label>
          <input value={major} onChange={(e) => setMajor(e.target.value)} className="input-base mt-1" />
        </Card>
        <Button fullWidth onClick={startInterview}>Start Interview (10 coins)</Button>
      </div>
    );
  }

  if (stage === "interview") {
    return (
      <div className="flex h-[calc(100vh-9rem)] flex-col pb-24">
        <div className="flex items-center justify-between mb-3 px-1">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-full bg-accent-soft flex items-center justify-center"><Icon name="ai" size={16} className="text-accent" /></div>
            <span className="text-sm font-semibold text-content-primary">Admissions Officer</span>
          </div>
          <div className={`flex h-10 w-10 items-center justify-center rounded-full border-4 ${timeLeft < 10 ? "border-danger text-danger" : "border-accent text-accent"}`}>
            <span className="text-sm font-bold">{timeLeft}</span>
          </div>
        </div>

        <div className="mb-3 rounded-xl border border-border bg-surface-elevated p-4 shadow-sm">
          <p className="text-[10px] font-bold text-content-faint uppercase tracking-wider mb-2">Question {currentQIndex + 1} of {questions.length}</p>
          <h2 className="text-sm font-semibold text-content-primary leading-relaxed">{questions[currentQIndex]}</h2>
        </div>

        <div className="flex-1 flex flex-col min-h-0">
          <textarea 
            value={answers[currentQIndex]} 
            onChange={(e) => { const newAns = [...answers]; newAns[currentQIndex] = e.target.value; setAnswers(newAns); }} 
            placeholder="Type your answer here..." 
            className="flex-1 w-full resize-none rounded-xl border border-border bg-surface-subtle p-3 text-sm text-content-primary placeholder:text-content-faint focus:border-accent focus:outline-none focus:ring-1 focus:ring-accent/20" 
          />
        </div>

        <div className="mt-3 flex gap-2">
          <button 
            onClick={toggleRecording} 
            className={`flex items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold transition-colors ${isRecording ? "bg-danger text-white animate-pulse" : "bg-surface-subtle border border-border text-content-primary"}`}
          >
            <Icon name="microphone" size={18} /> {isRecording ? "Stop" : "Mic"}
          </button>
          <Button fullWidth onClick={nextQuestion}>
            {currentQIndex === questions.length - 1 ? "Finish & Evaluate" : "Next Question"}
          </Button>
        </div>
      </div>
    );
  }

  if (stage === "evaluating") {
    return (
      <div className="flex h-full flex-col items-center justify-center text-center pb-24">
        <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 2 }} className="h-16 w-16 rounded-full border-t-4 border-accent mb-6" />
        <h2 className="text-lg font-semibold text-content-primary">AI is evaluating your responses...</h2>
        <p className="text-sm text-content-muted mt-2">Analyzing your tone, structure, and content.</p>
      </div>
    );
  }

  if (stage === "result" && result) {
    return (
      <div className="space-y-4 pb-24">
        <Card variant="glow" className="text-center py-6">
          <ScoreRing score={result.overall_score} />
          <h2 className="text-xl font-bold text-content-primary mt-4">Interview Score</h2>
        </Card>
        
        <Card>
          <h3 className="text-sm font-semibold text-content-primary mb-3">Breakdown</h3>
          <div className="space-y-3">
            <ScoreBar label="Content" score={result.dimensions.content} weight={25} icon="essay" />
            <ScoreBar label="Structure" score={result.dimensions.structure} weight={25} icon="match" />
            <ScoreBar label="Authenticity" score={result.dimensions.authenticity} weight={25} icon="user" />
            <ScoreBar label="Impact" score={result.dimensions.impact} weight={25} icon="sparkles" />
          </div>
        </Card>
        
        <Card>
          <h3 className="text-sm font-semibold text-success mb-2">Strengths</h3>
          <ul className="space-y-2">
            {result.strengths.map((s: string, i: number) => (
              <li key={i} className="flex gap-2 text-sm text-content-muted">
                <Icon name="check" size={16} className="text-success shrink-0" /> <span>{s}</span>
              </li>
            ))}
          </ul>
        </Card>
        
        <Card>
          <h3 className="text-sm font-semibold text-danger mb-2">Improvements</h3>
          <ul className="space-y-2">
            {result.improvements.map((s: string, i: number) => (
              <li key={i} className="flex gap-2 text-sm text-content-muted">
                <Icon name="close" size={16} className="text-danger shrink-0" /> <span>{s}</span>
              </li>
            ))}
          </ul>
        </Card>
        
        <Button fullWidth onClick={() => setStage("setup")}>Start New Interview</Button>
      </div>
    );
  }
  return null;
}