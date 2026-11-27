import { useCallback, useEffect, useRef, useState } from "react";

import { API_BASE_URL } from "@/lib/constants";
import {
  MicCapture,
  MicError,
  PcmPlayer,
  createAudioContext,
  requestMicrophone,
} from "@/lib/liveAudio";
import type {
  Emotion,
  Evaluation,
  Gender,
  Quota,
  SectionId,
  StageInfo,
  TranscriptTurn,
} from "@/lib/unispeak";
import { apiErrorMessage, unispeakService } from "@/services/unispeak";

/**
 * Client for WS /api/v1/interview/live (protocol: backend
 * app/services/live_interview_service.py). Auth = JWT in the first message.
 * The server conducts the session (exam stages, timers, task cards) and,
 * after the call, scores it on the same socket, then closes.
 */

export type SessionStatus =
  | "idle"
  | "connecting"
  | "live"
  | "ending"
  | "evaluating"
  | "ended"
  | "error";

export type EvaluationIssue = "too_short" | "failed" | null;

export interface StartOptions {
  scenario: string;
  voice: Gender;
  /** Let the AI help in Uzbek (beginners). */
  uzbek: boolean;
  university?: string;
  major?: string;
}

interface Persona {
  name: string;
  emotion: Emotion;
}

type ServerMessage =
  | {
      type: "ready";
      max_seconds: number;
      session_id: number;
      quota: Quota;
      scenario: string;
      mode: SectionId;
      persona: Persona;
      parts: string[];
      uzbek: boolean;
    }
  | ({ type: "stage" } & StageInfo)
  | { type: "transcript"; role: "user" | "model"; text: string }
  | { type: "transcript_sync"; turns: TranscriptTurn[] }
  | { type: "notice"; code: "not_heard" }
  | { type: "finished" }
  | { type: "emotion"; value: Emotion }
  | { type: "interrupted" }
  | { type: "turn_complete" }
  | { type: "session_end"; reason: string; counted: boolean; transcript: TranscriptTurn[] }
  | { type: "evaluating" }
  | { type: "evaluation"; session_id: number; result: Evaluation }
  | { type: "evaluation_unavailable"; reason: "too_short" | "failed" }
  | { type: "error"; message: string };

const CLOSE_MESSAGES: Record<number, string> = {
  4400: "Could not start the session. Please try again.",
  4401: "Your login expired. Close and reopen UniPrism, then try again.",
  4402: "Personal Mentor is a VIP feature. Get VIP to unlock it.",
  4403: "Your account has been suspended.",
  4409: "You already have a UniSpeak session open (maybe in another tab).",
  4429: "You've used all 5 free UniSpeak sessions for today. Come back tomorrow, or get Premium for unlimited sessions.",
  4503: "UniPrism is under maintenance. Please try again shortly.",
};

function liveSocketUrl(): string {
  // Prod builds use a same-origin API (API_BASE_URL === "").
  const base = API_BASE_URL || window.location.origin;
  return `${base.replace(/^http/, "ws")}/api/v1/interview/live`;
}

/** Append a streamed fragment to the last turn of the same speaker (unless it ended). */
function appendFragment(
  turns: TranscriptTurn[],
  role: TranscriptTurn["role"],
  text: string,
  newTurn = false,
) {
  const last = turns[turns.length - 1];
  if (last && last.role === role && !newTurn) {
    return [...turns.slice(0, -1), { role, text: last.text + text }];
  }
  return [...turns, { role, text }];
}

type WakeLock = { release: () => Promise<void> };

/** Longest wait for the last line to finish playing before ending a finished test. */
const FINISH_PLAYOUT_MS = 12_000;

export function useUniSpeakSession() {
  const [status, setStatus] = useState<SessionStatus>("idle");
  const [transcript, setTranscript] = useState<TranscriptTurn[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [endReason, setEndReason] = useState<string | null>(null);
  const [quota, setQuota] = useState<Quota | null>(null);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [micLevel, setMicLevel] = useState(0);
  const [muted, setMuted] = useState(false);
  const [modelSpeaking, setModelSpeaking] = useState(false);
  const [persona, setPersona] = useState<Persona | null>(null);
  const [emotion, setEmotion] = useState<Emotion>("neutral");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [evaluationIssue, setEvaluationIssue] = useState<EvaluationIssue>(null);
  const [retrying, setRetrying] = useState(false);
  const [stage, setStage] = useState<StageInfo | null>(null);
  const [stageSecondsLeft, setStageSecondsLeft] = useState(0);
  const [parts, setParts] = useState<string[]>([]);
  const [uzbek, setUzbek] = useState(false);
  const [notHeard, setNotHeard] = useState(false);
  const [finished, setFinished] = useState(false);
  const [counted, setCounted] = useState(true);

  const wsRef = useRef<WebSocket | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const micRef = useRef<MicCapture | null>(null);
  const playerRef = useRef<PcmPlayer | null>(null);
  const wakeLockRef = useRef<WakeLock | null>(null);
  const mutedRef = useRef(false);
  const audioEndSentRef = useRef(false);
  const statusRef = useRef<SessionStatus>("idle");
  const deadlineRef = useRef(0);
  const sessionIdRef = useRef<number | null>(null);
  const stageDeadlineRef = useRef(0);
  const modelTurnDoneRef = useRef(false);
  const finishTimerRef = useRef<number | null>(null);

  const setStatusBoth = useCallback((s: SessionStatus) => {
    statusRef.current = s;
    setStatus(s);
  }, []);

  const refreshQuota = useCallback(async () => {
    const data = await unispeakService.quota();
    setQuota(data);
    return data;
  }, []);

  /** For the avatar's mouth: read every animation frame, no re-renders. */
  const getModelLevel = useCallback(() => playerRef.current?.level() ?? 0, []);

  /** Stop mic + audio. Leaves transcript/status for the result screen. */
  const teardown = useCallback(() => {
    if (finishTimerRef.current !== null) window.clearInterval(finishTimerRef.current);
    finishTimerRef.current = null;
    micRef.current?.stop();
    micRef.current = null;
    playerRef.current?.flush();
    playerRef.current = null;
    void ctxRef.current?.close().catch(() => undefined);
    ctxRef.current = null;
    void wakeLockRef.current?.release().catch(() => undefined);
    wakeLockRef.current = null;
    setMicLevel(0);
    setModelSpeaking(false);
  }, []);

  const fail = useCallback(
    (message: string) => {
      setError(message);
      setStatusBoth("error");
      const ws = wsRef.current;
      wsRef.current = null;
      if (ws && ws.readyState <= WebSocket.OPEN) ws.close();
      teardown();
    },
    [setStatusBoth, teardown],
  );

  const onServerMessage = useCallback(
    (msg: ServerMessage) => {
      switch (msg.type) {
        case "ready": {
          setQuota(msg.quota);
          setPersona(msg.persona);
          setEmotion(msg.persona.emotion);
          setSessionId(msg.session_id);
          sessionIdRef.current = msg.session_id;
          setParts(msg.parts ?? []);
          setUzbek(Boolean(msg.uzbek));
          deadlineRef.current = Date.now() + msg.max_seconds * 1000;
          setSecondsLeft(msg.max_seconds);
          setStatusBoth("live");
          micRef.current?.start().catch(() => fail("Could not start the microphone."));
          // Keep the phone awake during a long test (best effort).
          const wl = (navigator as Navigator & {
            wakeLock?: { request: (t: "screen") => Promise<WakeLock> };
          }).wakeLock;
          wl?.request("screen")
            .then((lock) => (wakeLockRef.current = lock))
            .catch(() => undefined);
          break;
        }
        case "stage": {
          const { type: _type, ...info } = msg;
          setStage(info);
          stageDeadlineRef.current = info.seconds ? Date.now() + info.seconds * 1000 : 0;
          setStageSecondsLeft(info.seconds ?? 0);
          // Answers and preparation start fresh: never carry a muted mic into them.
          if (info.phase === "answer" || info.phase === "prep") {
            mutedRef.current = false;
            setMuted(false);
          }
          break;
        }
        case "transcript": {
          const newTurn = msg.role === "model" && modelTurnDoneRef.current;
          if (msg.role === "model") modelTurnDoneRef.current = false;
          setTranscript((t) => appendFragment(t, msg.role, msg.text, newTurn));
          if (msg.role === "user") setNotHeard(false);
          break;
        }
        case "transcript_sync":
          setTranscript(msg.turns);
          break;
        case "turn_complete":
          modelTurnDoneRef.current = true;
          break;
        case "notice":
          if (msg.code === "not_heard") setNotHeard(true);
          break;
        case "finished": {
          // The test is over: let the closing line play out, then end.
          setFinished(true);
          const started = Date.now();
          if (finishTimerRef.current !== null) window.clearInterval(finishTimerRef.current);
          finishTimerRef.current = window.setInterval(() => {
            const playing = playerRef.current?.isPlaying ?? false;
            if (playing && Date.now() - started < FINISH_PLAYOUT_MS) return;
            if (finishTimerRef.current !== null) window.clearInterval(finishTimerRef.current);
            finishTimerRef.current = null;
            const ws = wsRef.current;
            if (ws && ws.readyState === WebSocket.OPEN) {
              setStatusBoth("ending");
              ws.send(JSON.stringify({ type: "end" }));
            }
          }, 250);
          break;
        }
        case "emotion":
          setEmotion(msg.value);
          break;
        case "interrupted":
          playerRef.current?.flush();
          break;
        case "session_end":
          setTranscript(msg.transcript);
          setEndReason(msg.reason);
          setCounted(msg.counted !== false);
          setStage(null);
          if (statusRef.current === "live") setStatusBoth("ending");
          teardown();
          break;
        case "evaluating":
          setStatusBoth("evaluating");
          break;
        case "evaluation":
          setEvaluation(msg.result);
          setStatusBoth("ended");
          break;
        case "evaluation_unavailable":
          setEvaluationIssue(msg.reason);
          setStatusBoth("ended");
          break;
        case "error":
          setError(msg.message);
          break;
        default:
          break;
      }
    },
    [fail, setStatusBoth, teardown],
  );

  const start = useCallback(
    async (opts: StartOptions) => {
      if (["connecting", "live", "ending", "evaluating"].includes(statusRef.current)) return;
      setError(null);
      setEndReason(null);
      setTranscript([]);
      setEvaluation(null);
      setEvaluationIssue(null);
      setSessionId(null);
      sessionIdRef.current = null;
      setPersona(null);
      setMuted(false);
      mutedRef.current = false;
      audioEndSentRef.current = false;
      setStage(null);
      setParts([]);
      setNotHeard(false);
      setFinished(false);
      setCounted(true);
      modelTurnDoneRef.current = false;
      setStatusBoth("connecting");

      // 1) Audio context + mic inside the tap (gesture-only on iOS / Telegram).
      let stream: MediaStream;
      try {
        ctxRef.current = createAudioContext();
        stream = await requestMicrophone();
      } catch (err) {
        fail(err instanceof MicError ? err.message : "Could not access the microphone.");
        return;
      }
      const ctx = ctxRef.current;
      playerRef.current = new PcmPlayer(ctx);

      // 2) Quota check; this request also refreshes an expired JWT via api.ts.
      try {
        const q = await refreshQuota();
        if (q.remaining <= 0) {
          stream.getTracks().forEach((t) => t.stop());
          fail(CLOSE_MESSAGES[4429]);
          return;
        }
      } catch {
        stream.getTracks().forEach((t) => t.stop());
        fail("Network error. Check your connection and try again.");
        return;
      }

      // 3) Mic -> socket. Muted = stop sending and tell the model once.
      micRef.current = new MicCapture(ctx, stream, (pcm, level) => {
        const ws = wsRef.current;
        if (!ws || ws.readyState !== WebSocket.OPEN || statusRef.current !== "live") return;
        if (mutedRef.current) {
          if (!audioEndSentRef.current) {
            audioEndSentRef.current = true;
            ws.send(JSON.stringify({ type: "audio_end" }));
          }
          setMicLevel(0);
          return;
        }
        audioEndSentRef.current = false;
        ws.send(pcm);
        setMicLevel(level);
      });

      // 4) Socket.
      const ws = new WebSocket(liveSocketUrl());
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;
      ws.onopen = () => {
        ws.send(
          JSON.stringify({
            type: "auth",
            token: localStorage.getItem("access_token") ?? "",
            scenario: opts.scenario,
            voice: opts.voice,
            uzbek: opts.uzbek,
            university: opts.university ?? "",
            major: opts.major ?? "",
          }),
        );
      };
      ws.onmessage = (e: MessageEvent<ArrayBuffer | string>) => {
        if (wsRef.current !== ws) return;
        if (typeof e.data !== "string") {
          playerRef.current?.play(e.data);
          return;
        }
        try {
          onServerMessage(JSON.parse(e.data) as ServerMessage);
        } catch {
          /* ignore malformed frames */
        }
      };
      ws.onclose = (e) => {
        if (wsRef.current !== ws) return; // superseded or already handled
        wsRef.current = null;
        const known = CLOSE_MESSAGES[e.code];
        if (known) {
          fail(known);
          return;
        }
        if (statusRef.current === "connecting") {
          fail("Could not reach the AI speaker. Try again in a moment.");
          return;
        }
        teardown();
        // Socket dropped while scoring: the server still saves the score; offer a retry.
        if (statusRef.current === "evaluating") setEvaluationIssue("failed");
        if (statusRef.current !== "error") setStatusBoth("ended");
        void refreshQuota().catch(() => undefined);
      };
    },
    [fail, onServerMessage, refreshQuota, setStatusBoth, teardown],
  );

  /** Finish the session; the server replies with session_end, then the score. */
  const stop = useCallback(() => {
    const ws = wsRef.current;
    micRef.current?.stop();
    micRef.current = null;
    playerRef.current?.flush();
    if (ws && ws.readyState === WebSocket.OPEN) {
      setStatusBoth("ending");
      ws.send(JSON.stringify({ type: "end" }));
    } else {
      teardown();
      setStatusBoth("ended");
    }
  }, [setStatusBoth, teardown]);

  const sendControl = useCallback((type: "next" | "help") => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type }));
  }, []);

  /** Done with this answer / skip the rest of the preparation time. */
  const next = useCallback(() => sendControl("next"), [sendControl]);

  /** Ask the examiner to explain the current question in Uzbek. */
  const askHelp = useCallback(() => sendControl("help"), [sendControl]);

  const toggleMute = useCallback(() => {
    mutedRef.current = !mutedRef.current;
    setMuted(mutedRef.current);
  }, []);

  /** Ask the server to score again (live scoring failed or the socket dropped). */
  const retryEvaluation = useCallback(async () => {
    const id = sessionIdRef.current;
    if (id === null) return;
    setRetrying(true);
    setError(null);
    try {
      const detail = await unispeakService.evaluate(id);
      if (detail.evaluation) {
        setEvaluation(detail.evaluation);
        setEvaluationIssue(null);
      }
    } catch (err) {
      setError(apiErrorMessage(err, "Scoring failed. Please try again in a minute."));
    } finally {
      setRetrying(false);
    }
  }, []);

  const reset = useCallback(() => {
    setStatusBoth("idle");
    setTranscript([]);
    setError(null);
    setEndReason(null);
    setEvaluation(null);
    setEvaluationIssue(null);
    setPersona(null);
    setSessionId(null);
    sessionIdRef.current = null;
    setStage(null);
    setParts([]);
    setNotHeard(false);
    setFinished(false);
  }, [setStatusBoth]);

  // Countdown + "AI is speaking" indicator while live.
  useEffect(() => {
    if (status !== "live") return;
    const id = setInterval(() => {
      setSecondsLeft(Math.max(0, Math.round((deadlineRef.current - Date.now()) / 1000)));
      if (stageDeadlineRef.current) {
        setStageSecondsLeft(Math.max(0, Math.ceil((stageDeadlineRef.current - Date.now()) / 1000)));
      }
      setModelSpeaking(playerRef.current?.isPlaying ?? false);
    }, 200);
    return () => clearInterval(id);
  }, [status]);

  // Leaving the page ends the session (the server still scores and saves it).
  useEffect(
    () => () => {
      const ws = wsRef.current;
      wsRef.current = null;
      if (ws && ws.readyState <= WebSocket.OPEN) ws.close(1000);
      teardown();
    },
    [teardown],
  );

  return {
    status,
    transcript,
    error,
    endReason,
    quota,
    secondsLeft,
    micLevel,
    muted,
    modelSpeaking,
    persona,
    emotion,
    sessionId,
    evaluation,
    evaluationIssue,
    retrying,
    stage,
    stageSecondsLeft,
    parts,
    uzbek,
    notHeard,
    finished,
    counted,
    getModelLevel,
    start,
    stop,
    next,
    askHelp,
    toggleMute,
    retryEvaluation,
    reset,
    refreshQuota,
  };
}
