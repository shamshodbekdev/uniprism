import { useCallback, useEffect, useRef, useState } from "react";

import api from "@/services/api";
import { API_BASE_URL } from "@/lib/constants";
import {
  MicCapture,
  MicError,
  PcmPlayer,
  createAudioContext,
  requestMicrophone,
} from "@/lib/liveAudio";

/**
 * Client for WS /api/v1/interview/live (protocol: backend
 * app/services/live_interview_service.py). Auth = JWT in the first message.
 */

export type PersonaId = "friendly_officer" | "tough_tutor" | "ielts_examiner";
export type LiveStatus = "idle" | "connecting" | "live" | "ending" | "ended" | "error";

export interface TranscriptTurn {
  role: "user" | "model";
  text: string;
}

export interface LiveQuota {
  limit: number;
  used: number;
  remaining: number;
  resets_at: string;
}

export interface StartOptions {
  persona: PersonaId;
  university?: string;
  major?: string;
}

type ServerMessage =
  | { type: "ready"; max_seconds: number; session_id: number; quota: LiveQuota }
  | { type: "transcript"; role: "user" | "model"; text: string }
  | { type: "interrupted" }
  | { type: "turn_complete" }
  | { type: "session_end"; reason: string; transcript: TranscriptTurn[] }
  | { type: "error"; message: string };

const CLOSE_MESSAGES: Record<number, string> = {
  4400: "Could not start the session. Please try again.",
  4401: "Your login expired. Close and reopen UniPrism, then try again.",
  4403: "Your account has been suspended.",
  4409: "You already have a speaking session open (maybe in another tab).",
  4429: "You've used all your speaking sessions for today. Come back tomorrow!",
  4503: "UniPrism is under maintenance. Please try again shortly.",
};

function liveSocketUrl(): string {
  // Prod builds use a same-origin API (API_BASE_URL === "").
  const base = API_BASE_URL || window.location.origin;
  return `${base.replace(/^http/, "ws")}/api/v1/interview/live`;
}

/** Append a streamed fragment to the last turn of the same speaker. */
function appendFragment(turns: TranscriptTurn[], role: TranscriptTurn["role"], text: string) {
  const last = turns[turns.length - 1];
  if (last && last.role === role) {
    return [...turns.slice(0, -1), { role, text: last.text + text }];
  }
  return [...turns, { role, text }];
}

export function useLiveInterview() {
  const [status, setStatus] = useState<LiveStatus>("idle");
  const [transcript, setTranscript] = useState<TranscriptTurn[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [endReason, setEndReason] = useState<string | null>(null);
  const [quota, setQuota] = useState<LiveQuota | null>(null);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [micLevel, setMicLevel] = useState(0);
  const [muted, setMuted] = useState(false);
  const [modelSpeaking, setModelSpeaking] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const micRef = useRef<MicCapture | null>(null);
  const playerRef = useRef<PcmPlayer | null>(null);
  const mutedRef = useRef(false);
  const audioEndSentRef = useRef(false);
  const statusRef = useRef<LiveStatus>("idle");
  const deadlineRef = useRef(0);

  const setStatusBoth = useCallback((s: LiveStatus) => {
    statusRef.current = s;
    setStatus(s);
  }, []);

  const refreshQuota = useCallback(async () => {
    const { data } = await api.get<LiveQuota>("/interview/speaking/quota");
    setQuota(data);
    return data;
  }, []);

  /** Stop mic + audio. Leaves the transcript and status for the result screen. */
  const teardown = useCallback(() => {
    micRef.current?.stop();
    micRef.current = null;
    playerRef.current?.flush();
    playerRef.current = null;
    void ctxRef.current?.close().catch(() => undefined);
    ctxRef.current = null;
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
          deadlineRef.current = Date.now() + msg.max_seconds * 1000;
          setSecondsLeft(msg.max_seconds);
          setStatusBoth("live");
          const ctx = ctxRef.current;
          const mic = micRef.current;
          if (ctx && mic) {
            mic.start().catch(() => fail("Could not start the microphone."));
          }
          break;
        }
        case "transcript":
          setTranscript((t) => appendFragment(t, msg.role, msg.text));
          break;
        case "interrupted":
          playerRef.current?.flush();
          break;
        case "session_end":
          setTranscript(msg.transcript);
          setEndReason(msg.reason);
          break;
        case "error":
          setError(msg.message);
          break;
        default:
          break;
      }
    },
    [fail, setStatusBoth],
  );

  const start = useCallback(
    async (opts: StartOptions) => {
      if (statusRef.current === "connecting" || statusRef.current === "live") return;
      setError(null);
      setEndReason(null);
      setTranscript([]);
      setMuted(false);
      mutedRef.current = false;
      audioEndSentRef.current = false;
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
            persona: opts.persona,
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
          fail("Could not reach the voice interviewer. Try again in a moment.");
          return;
        }
        teardown();
        setStatusBoth("ended");
        void refreshQuota().catch(() => undefined);
      };
    },
    [fail, onServerMessage, refreshQuota, setStatusBoth, teardown],
  );

  /** Finish the interview; the server replies with session_end + the transcript. */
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

  const toggleMute = useCallback(() => {
    mutedRef.current = !mutedRef.current;
    setMuted(mutedRef.current);
  }, []);

  const reset = useCallback(() => {
    setStatusBoth("idle");
    setTranscript([]);
    setError(null);
    setEndReason(null);
  }, [setStatusBoth]);

  // Countdown + "AI is speaking" indicator while live.
  useEffect(() => {
    if (status !== "live") return;
    const id = setInterval(() => {
      setSecondsLeft(Math.max(0, Math.round((deadlineRef.current - Date.now()) / 1000)));
      setModelSpeaking(playerRef.current?.isPlaying ?? false);
    }, 200);
    return () => clearInterval(id);
  }, [status]);

  // Leaving the page ends the session.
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
    start,
    stop,
    toggleMute,
    reset,
    refreshQuota,
  };
}
