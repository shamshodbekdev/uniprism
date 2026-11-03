import { useCallback, useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  LiveKitRoom,
  RoomAudioRenderer,
  VideoTrack,
  isTrackReference,
  useChat,
  useConnectionState,
  useLocalParticipant,
  useRemoteParticipants,
  useRoomContext,
  useTracks,
  type TrackReferenceOrPlaceholder,
} from "@livekit/components-react";
import {
  ConnectionState,
  DisconnectReason,
  RoomEvent,
  Track,
  createLocalTracks,
  type AudioCaptureOptions,
  type LocalTrack,
  type Participant,
  type RemoteParticipant,
  type RoomConnectOptions,
  type RoomOptions,
  type VideoCaptureOptions,
} from "livekit-client";

import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { Avatar, PostCallModal } from "@/components/social/PostCallModal";
import api from "@/services/api";
import { telegramIdFromIdentity } from "@/services/social";
import type { CallPartner } from "@/types/social";

/* ------------------------------------------------------------------ */
/* Types & helpers                                                     */
/* ------------------------------------------------------------------ */

interface LiveKitSession {
  token: string;
  url: string;
  room: string;
  identity: string;
  name: string;
}

type Stage = "idle" | "preparing" | "connected";

const AUDIO_OPTIONS: AudioCaptureOptions = { echoCancellation: true, noiseSuppression: true, autoGainControl: true };
const VIDEO_OPTIONS: VideoCaptureOptions = { resolution: { width: 640, height: 480, frameRate: 24 }, facingMode: "user" };

const ROOM_OPTIONS: RoomOptions = {
  adaptiveStream: true,
  dynacast: true,
  videoCaptureDefaults: VIDEO_OPTIONS,
  audioCaptureDefaults: AUDIO_OPTIONS,
};

const CONNECT_OPTIONS: RoomConnectOptions = {
  autoSubscribe: true,
  maxRetries: 3,
  websocketTimeout: 15_000,
  peerConnectionTimeout: 20_000,
};

/** Max time to wait for the camera/mic permission prompt (Telegram Desktop can hang forever). */
const MEDIA_TIMEOUT_MS = 20_000;
/** Max time to wait for the room to reach "Connected" before giving up. */
const CONNECT_TIMEOUT_MS = 30_000;

interface LocalMedia {
  tracks: LocalTrack[];
  /** Shown in the room when we could not get camera and/or mic. */
  warning: string | null;
}

/** createLocalTracks with a timeout; tracks that arrive after the timeout are stopped. */
function createTracksWithTimeout(audio: boolean, video: boolean): Promise<LocalTrack[]> {
  return new Promise((resolve, reject) => {
    let done = false;
    const timer = setTimeout(() => {
      done = true;
      reject(new DOMException("Timed out waiting for camera/microphone", "TimeoutError"));
    }, MEDIA_TIMEOUT_MS);
    createLocalTracks({ audio: audio ? AUDIO_OPTIONS : false, video: video ? VIDEO_OPTIONS : false }).then(
      (tracks) => {
        if (done) return tracks.forEach((t) => t.stop());
        done = true;
        clearTimeout(timer);
        resolve(tracks);
      },
      (err) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        reject(err);
      },
    );
  });
}

/** Telegram photo the backend put in the LiveKit token metadata (public info only). */
function participantPhotoUrl(p: Participant): string | null {
  if (!p.metadata) return null;
  try {
    const url = (JSON.parse(p.metadata) as { photo_url?: unknown }).photo_url;
    return typeof url === "string" && url.startsWith("https://") ? url : null;
  } catch {
    return null;
  }
}

function errorName(err: unknown): string {
  return err && typeof err === "object" && "name" in err ? String((err as { name: unknown }).name) : "";
}

/**
 * Capture camera + mic ONCE, inside the user's tap (iOS / Telegram WebViews only
 * honour permission prompts from a user gesture). The resulting tracks are
 * published as-is after connecting, so LiveKit never calls getUserMedia a
 * second time outside the gesture — that second call is what Telegram blocks.
 *
 * Never throws: if media is unavailable the user still joins to watch + chat.
 */
async function acquireLocalMedia(): Promise<LocalMedia> {
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
    return {
      tracks: [],
      warning: "This Telegram app doesn't allow camera/microphone. You can watch and chat — or open UniPrism in Telegram on your phone.",
    };
  }

  const attempts: Array<[boolean, boolean]> = [
    [true, true],
    [true, false],
    [false, true],
  ];
  let lastError: unknown = null;
  for (const [audio, video] of attempts) {
    try {
      const tracks = await createTracksWithTimeout(audio, video);
      const warning = !video
        ? "Camera unavailable — joined with microphone only."
        : !audio
          ? "Microphone unavailable — joined with camera only."
          : null;
      return { tracks, warning };
    } catch (err) {
      lastError = err;
      const name = errorName(err);
      // Denied or hung: retrying other combinations would just prompt/hang again.
      if (name === "NotAllowedError" || name === "SecurityError" || name === "TimeoutError") break;
    }
  }

  const name = errorName(lastError);
  console.warn("[LiveChat] media unavailable:", lastError);
  const warning =
    name === "NotAllowedError" || name === "SecurityError"
      ? "Camera/microphone access was denied. You can watch and chat — allow access in Telegram/system settings, then tap the camera button."
      : name === "NotFoundError"
        ? "No camera or microphone found. You can watch and chat."
        : name === "TimeoutError"
          ? "Camera permission didn't respond. You can watch and chat — tap the camera button to try again."
          : "Camera/microphone are busy or unavailable. You can watch and chat — close other apps using them and tap the camera button.";
  return { tracks: [], warning };
}

/* ------------------------------------------------------------------ */
/* Page                                                                */
/* ------------------------------------------------------------------ */

export default function LiveChat() {
  const [stage, setStage] = useState<Stage>("idle");
  const [session, setSession] = useState<LiveKitSession | null>(null);
  const [media, setMedia] = useState<LocalMedia>({ tracks: [], warning: null });
  const [error, setError] = useState<string | null>(null);
  const cancelledRef = useRef(false);
  const mediaRef = useRef<LocalMedia>(media);
  mediaRef.current = media;

  // Everyone we shared the room with this session → rated in the post-call modal.
  const partnersRef = useRef<Map<number, CallPartner>>(new Map());
  const [ratingQueue, setRatingQueue] = useState<CallPartner[]>([]);
  const closeRating = useCallback(() => setRatingQueue([]), []);
  const trackPartner = useCallback((partner: CallPartner) => {
    partnersRef.current.set(partner.telegramId, partner);
  }, []);

  const stopLocalTracks = useCallback(() => {
    mediaRef.current.tracks.forEach((t) => t.stop());
  }, []);

  // Release camera/mic if the page is closed mid-call.
  useEffect(() => stopLocalTracks, [stopLocalTracks]);

  const start = async () => {
    cancelledRef.current = false;
    partnersRef.current = new Map();
    setRatingQueue([]);
    setError(null);
    setStage("preparing");
    let acquired: LocalMedia = { tracks: [], warning: null };
    try {
      // Must run first, directly from the tap (user-gesture requirement).
      acquired = await acquireLocalMedia();
      const { data } = await api.get<LiveKitSession>("/live-chat/token");
      if (cancelledRef.current) {
        acquired.tracks.forEach((t) => t.stop());
        return;
      }
      setMedia(acquired);
      setSession(data);
      setStage("connected");
    } catch (err) {
      acquired.tracks.forEach((t) => t.stop());
      if (cancelledRef.current) return;
      console.error("[LiveChat] token request failed:", err);
      setError("Could not start video chat. Please close and reopen the app, then try again.");
      setStage("idle");
    }
  };

  const cancel = () => {
    cancelledRef.current = true;
    setStage("idle");
  };

  // Stable callbacks: LiveKitRoom re-runs its connect effect when these change.
  const leave = useCallback(
    (reason?: string) => {
      stopLocalTracks();
      setMedia({ tracks: [], warning: null });
      setSession(null);
      setStage("idle");
      if (reason) setError(reason);

      // Call is over (End Chat, partner/server disconnect, network loss):
      // ask the user to rate whoever they talked to.
      const met = [...partnersRef.current.values()];
      partnersRef.current = new Map();
      if (met.length > 0) setRatingQueue(met);
    },
    [stopLocalTracks],
  );

  const handleDisconnected = useCallback(
    (reason?: DisconnectReason) => {
      if (reason === DisconnectReason.CLIENT_INITIATED || reason === undefined) leave();
      else if (reason === DisconnectReason.DUPLICATE_IDENTITY) leave("You joined from another device or tab.");
      else if (reason === DisconnectReason.ROOM_DELETED) leave("The chat room was closed.");
      else leave(`Connection to the video server was lost (${DisconnectReason[reason] ?? reason}). Tap Start to reconnect.`);
    },
    [leave],
  );

  const handleError = useCallback(
    (e: Error) => {
      console.error("[LiveKit]", e);
      leave(`Could not connect to the video server: ${e.message}`);
    },
    [leave],
  );

  const handleMediaFailure = useCallback((failure?: unknown) => {
    console.warn("[LiveKit] media device failure:", failure);
  }, []);

  const handleEnd = useCallback(() => leave(), [leave]);
  // The other side pressed End Chat (or dropped): end here too so BOTH users
  // get the rating modal instead of one of them sitting in an empty room.
  const handlePartnerLeft = useCallback(() => leave(), [leave]);

  if (stage === "connected" && session) {
    return (
      <LiveKitRoom
        serverUrl={session.url}
        token={session.token}
        connect
        // Tracks are pre-captured in start() and published by ConnectedRoom.
        audio={false}
        video={false}
        options={ROOM_OPTIONS}
        connectOptions={CONNECT_OPTIONS}
        onDisconnected={handleDisconnected}
        onError={handleError}
        onMediaDeviceFailure={handleMediaFailure}
        className="flex h-screen flex-col bg-surface-primary"
      >
        <ConnectedRoom
          session={session}
          media={media}
          onEnd={handleEnd}
          onFail={leave}
          onPartnerSeen={trackPartner}
          onPartnerLeft={handlePartnerLeft}
        />
        <RoomAudioRenderer />
      </LiveKitRoom>
    );
  }

  if (stage === "preparing") {
    return (
      <div className="flex h-[calc(100vh-8.5rem)] flex-col items-center justify-center bg-surface-primary px-4">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
          className="relative mb-6 h-24 w-24"
        >
          <div className="absolute inset-0 rounded-full border-4 border-accent/20" />
          <div className="absolute inset-0 rounded-full border-t-4 border-accent" />
        </motion.div>
        <h2 className="text-xl font-bold text-content-primary">Preparing camera...</h2>
        <p className="mt-2 max-w-xs text-center text-sm text-content-muted">
          Allow camera and microphone access when asked.
        </p>
        <Button variant="secondary" className="mt-8" onClick={cancel}>
          Cancel
        </Button>
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col items-center justify-center bg-surface-primary px-4">
      <div className="mb-6 flex h-24 w-24 items-center justify-center rounded-[2rem] border border-border bg-surface-elevated shadow-2xl">
        <Icon name="chat" size={48} strokeWidth={1.5} className="text-accent" />
      </div>
      <h1 className="text-3xl font-extrabold text-content-primary">Live Video Chat</h1>
      <p className="mt-2 max-w-xs text-center text-sm text-content-muted">
        Connect with a random student. Real-time video, audio, and text.
      </p>
      {error && (
        <div className="mt-6 max-w-xs rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-center text-xs text-danger">
          {error}
        </div>
      )}
      <Button fullWidth onClick={start} className="mt-8 h-14 max-w-xs rounded-2xl bg-accent text-base font-semibold">
        Start Video Chat
      </Button>

      <PostCallModal partners={ratingQueue} onClose={closeRating} />
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* In-room UI (must be rendered inside <LiveKitRoom>)                  */
/* ------------------------------------------------------------------ */

function ConnectedRoom({
  session,
  media,
  onEnd,
  onFail,
  onPartnerSeen,
  onPartnerLeft,
}: {
  session: LiveKitSession;
  media: LocalMedia;
  onEnd: () => void;
  onFail: (reason: string) => void;
  onPartnerSeen: (partner: CallPartner) => void;
  /** Fired when the last real partner leaves the room after a call happened. */
  onPartnerLeft: () => void;
}) {
  const room = useRoomContext();
  const connectionState = useConnectionState();
  const publishedRef = useRef(false);

  // Publish the tracks captured during the user's tap (no second getUserMedia).
  useEffect(() => {
    if (connectionState !== ConnectionState.Connected || publishedRef.current) return;
    publishedRef.current = true;
    media.tracks.forEach((track) => {
      room.localParticipant.publishTrack(track).catch((e) => {
        console.warn("[LiveKit] publish failed:", track.kind, e);
        setDeviceError(`Could not share your ${track.kind === Track.Kind.Video ? "camera" : "microphone"}.`);
      });
    });
  }, [connectionState, media.tracks, room]);

  // Never sit on "Connecting..." forever.
  const everConnectedRef = useRef(false);
  if (connectionState === ConnectionState.Connected) everConnectedRef.current = true;
  useEffect(() => {
    if (everConnectedRef.current) return;
    const timer = setTimeout(() => {
      if (!everConnectedRef.current) {
        onFail("Could not reach the video server. Check your internet connection (or turn off VPN) and try again.");
      }
    }, CONNECT_TIMEOUT_MS);
    return () => clearTimeout(timer);
  }, [onFail]);

  const remoteParticipants = useRemoteParticipants();

  // Remember every partner (by Telegram ID) so we can offer rating after the call.
  const myTelegramId = telegramIdFromIdentity(session.identity);
  useEffect(() => {
    for (const p of remoteParticipants) {
      const telegramId = telegramIdFromIdentity(p.identity);
      // Skip unknown identities and our own account joined from another device.
      if (telegramId === null || telegramId === myTelegramId) continue;
      onPartnerSeen({ telegramId, name: p.name || `User #${telegramId}`, photoUrl: participantPhotoUrl(p) });
    }
  }, [remoteParticipants, myTelegramId, onPartnerSeen]);

  // A partner disconnecting (End Chat, closed app, lost network) ends the call
  // on this side as well, once nobody else is left to talk to. LiveKit removes
  // the participant from room.remoteParticipants before emitting the event.
  useEffect(() => {
    const isPartner = (p: RemoteParticipant) => {
      const id = telegramIdFromIdentity(p.identity);
      return id !== null && id !== myTelegramId;
    };
    const onParticipantLeft = (left: RemoteParticipant) => {
      if (!isPartner(left)) return; // e.g. our own second device
      const stillHere = [...room.remoteParticipants.values()].some((p) => p.identity !== left.identity && isPartner(p));
      if (!stillHere) onPartnerLeft();
    };
    room.on(RoomEvent.ParticipantDisconnected, onParticipantLeft);
    return () => {
      room.off(RoomEvent.ParticipantDisconnected, onParticipantLeft);
    };
  }, [room, myTelegramId, onPartnerLeft]);
  const { localParticipant, isMicrophoneEnabled, isCameraEnabled } = useLocalParticipant();
  const { chatMessages, send, isSending } = useChat();

  const cameraTracks = useTracks([{ source: Track.Source.Camera, withPlaceholder: true }], {
    onlySubscribed: false,
  });
  const localTrack = cameraTracks.find((t) => t.participant.isLocal);
  const remoteTracks = cameraTracks.filter((t) => !t.participant.isLocal);

  const [input, setInput] = useState("");
  const [deviceError, setDeviceError] = useState<string | null>(media.warning);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages.length]);

  const isLive = connectionState === ConnectionState.Connected;
  const onlineCount = remoteParticipants.length + 1;

  const toggleMic = async () => {
    try {
      setDeviceError(null);
      await localParticipant.setMicrophoneEnabled(!isMicrophoneEnabled);
    } catch {
      setDeviceError("Microphone unavailable or permission denied.");
    }
  };

  const toggleCamera = async () => {
    try {
      setDeviceError(null);
      await localParticipant.setCameraEnabled(!isCameraEnabled);
    } catch {
      setDeviceError("Camera unavailable or permission denied.");
    }
  };

  const sendMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed || !isLive || isSending) return;
    setInput("");
    try {
      await send(trimmed.slice(0, 500));
    } catch (e) {
      console.warn("[LiveKit] chat send failed:", e);
      setInput(trimmed);
    }
    inputRef.current?.focus();
  };

  return (
    <>
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border bg-surface-elevated px-4 py-3">
        <div className="flex items-center gap-3">
          <span
            className={`h-2 w-2 rounded-full ${
              isLive && remoteParticipants.length > 0
                ? "animate-pulse bg-success"
                : isLive
                  ? "bg-warning"
                  : "bg-danger"
            }`}
          />
          <p className="text-sm font-bold">Live Video Chat</p>
          <span className="text-xs text-content-muted">{onlineCount} online</span>
        </div>
        <button onClick={onEnd} className="text-xs font-semibold text-danger">
          End Chat
        </button>
      </div>

      {/* Video area */}
      <div className="relative flex-1 overflow-hidden bg-black">
        {remoteTracks.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-white/80">
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
              className="relative h-12 w-12"
            >
              <div className="absolute inset-0 rounded-full border-4 border-white/20" />
              <div className="absolute inset-0 rounded-full border-t-4 border-accent" />
            </motion.div>
            <p className="text-sm">
              {connectionState === ConnectionState.Connected
                ? "Waiting for a partner to join..."
                : connectionState === ConnectionState.Reconnecting
                  ? "Reconnecting..."
                  : "Connecting..."}
            </p>
          </div>
        ) : (
          <div
            className={`grid h-full w-full gap-1 ${
              remoteTracks.length === 1 ? "grid-cols-1" : remoteTracks.length <= 4 ? "grid-cols-2" : "grid-cols-3"
            }`}
          >
            {remoteTracks.map((t) => (
              <RemoteTile key={`${t.participant.identity}-${t.source}`} trackRef={t} />
            ))}
          </div>
        )}

        {/* Local preview (picture-in-picture) */}
        <div className="absolute bottom-4 right-4 h-40 w-28 overflow-hidden rounded-xl border-2 border-accent bg-black shadow-lg">
          {localTrack && isTrackReference(localTrack) && isCameraEnabled ? (
            <VideoTrack trackRef={localTrack} className="h-full w-full -scale-x-100 object-cover" />
          ) : (
            <div className="absolute inset-0 flex items-center justify-center bg-black/80">
              <Icon name="video-off" size={24} className="text-white" />
            </div>
          )}
          <span className="absolute bottom-1 left-1 max-w-[90%] truncate rounded bg-black/60 px-1.5 py-0.5 text-[10px] text-white">
            {session.name} (you)
          </span>
        </div>

        {deviceError && (
          <button
            onClick={() => setDeviceError(null)}
            className="absolute left-1/2 top-3 w-[90%] max-w-sm -translate-x-1/2 rounded-xl bg-danger/90 px-3 py-2 text-center text-xs text-white"
          >
            {deviceError}
          </button>
        )}
      </div>

      {/* Controls */}
      <div className="flex items-center justify-center gap-3 border-t border-border bg-surface-elevated px-4 py-3">
        <button
          onClick={toggleMic}
          aria-label={isMicrophoneEnabled ? "Mute microphone" : "Unmute microphone"}
          className={`rounded-full p-3 ${!isMicrophoneEnabled ? "bg-danger text-white" : "bg-surface-subtle text-content-primary"}`}
        >
          <Icon name={isMicrophoneEnabled ? "mic" : "mic-off"} size={20} />
        </button>
        <button
          onClick={toggleCamera}
          aria-label={isCameraEnabled ? "Turn camera off" : "Turn camera on"}
          className={`rounded-full p-3 ${!isCameraEnabled ? "bg-danger text-white" : "bg-surface-subtle text-content-primary"}`}
        >
          <Icon name={isCameraEnabled ? "video" : "video-off"} size={20} />
        </button>
        <button onClick={onEnd} aria-label="End chat" className="rounded-full bg-danger p-3 text-white">
          <Icon name="phone-off" size={20} />
        </button>
      </div>

      {/* Chat messages */}
      <div className="h-48 overflow-y-auto border-t border-border bg-surface-elevated p-3">
        {chatMessages.length === 0 && (
          <p className="text-center text-xs text-content-muted">Say hi! Messages are visible to everyone in the room.</p>
        )}
        {chatMessages.map((msg) => {
          const isMe = msg.from?.identity === session.identity;
          const name = isMe ? "You" : msg.from?.name || msg.from?.identity || "Unknown";
          return (
            <div key={msg.id} className="mb-1 text-xs text-content-primary">
              <b className={isMe ? "text-accent" : undefined}>{name}:</b> {msg.message}
            </div>
          );
        })}
        <div ref={messagesEndRef} />
      </div>

      {/* Chat input */}
      <div className="flex items-center gap-2 border-t border-border p-2">
        <input
          ref={inputRef}
          value={input}
          maxLength={500}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
          placeholder={isLive ? "Type a message..." : "Connecting..."}
          disabled={!isLive}
          className="flex-1 rounded-full bg-surface-subtle px-3 py-2 text-sm text-content-primary placeholder:text-content-muted"
        />
        <Button onClick={sendMessage} disabled={!isLive || isSending} className="h-9 w-9 rounded-full p-0">
          <Icon name="send" size={16} />
        </Button>
      </div>
    </>
  );
}

function RemoteTile({ trackRef }: { trackRef: TrackReferenceOrPlaceholder }) {
  const name = trackRef.participant.name || trackRef.participant.identity;
  const hasVideo = isTrackReference(trackRef) && !trackRef.publication.isMuted;

  return (
    <div className="relative h-full w-full overflow-hidden bg-black">
      {hasVideo && isTrackReference(trackRef) ? (
        <VideoTrack trackRef={trackRef} className="h-full w-full object-cover" />
      ) : (
        <div className="flex h-full w-full flex-col items-center justify-center gap-2 text-white/80">
          <Avatar name={name} photoUrl={participantPhotoUrl(trackRef.participant)} size="lg" />
          <Icon name="video-off" size={18} />
        </div>
      )}
      <span className="absolute left-2 top-2 max-w-[80%] truncate rounded bg-black/60 px-2 py-0.5 text-xs text-white">
        {name}
      </span>
    </div>
  );
}
