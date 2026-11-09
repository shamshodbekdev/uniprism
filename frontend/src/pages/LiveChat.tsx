import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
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
import { Modal } from "@/components/ui/Modal";
import { Skeleton } from "@/components/ui/Skeleton";
import { Icon } from "@/components/icons";
import { Avatar, PostCallModal } from "@/components/social/PostCallModal";
import { socialService, telegramIdFromIdentity } from "@/services/social";
import {
  STUDY_ROOM_CAPACITY,
  STUDY_ROOM_ID_RE,
  studyRoomService,
  type JoinMode,
  type StudyInvite,
  type StudySession,
} from "@/services/studyRooms";
import { usePolling } from "@/hooks/usePolling";
import { useToastStore } from "@/store/toastStore";
import { TELEGRAM_BOT_USERNAME } from "@/lib/constants";
import type { CallPartner, Friend } from "@/types/social";

/* ------------------------------------------------------------------ */
/* Types & helpers                                                     */
/* ------------------------------------------------------------------ */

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

const INVITE_POLL_MS = 8_000;

export default function LiveChat() {
  const [params, setParams] = useSearchParams();
  const linkRoom = params.get("room");
  const invitedRoom = linkRoom && STUDY_ROOM_ID_RE.test(linkRoom) ? linkRoom : null;

  const [stage, setStage] = useState<Stage>("idle");
  const [session, setSession] = useState<StudySession | null>(null);
  const [media, setMedia] = useState<LocalMedia>({ tracks: [], warning: null });
  const [error, setError] = useState<string | null>(null);
  const [invites, setInvites] = useState<StudyInvite[]>([]);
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

  const loadInvites = useCallback(async () => {
    try {
      setInvites(await studyRoomService.listInvites());
    } catch {
      /* keep the last list */
    }
  }, []);
  usePolling(loadInvites, INVITE_POLL_MS, stage === "idle");

  const start = async (mode: JoinMode) => {
    cancelledRef.current = false;
    partnersRef.current = new Map();
    setRatingQueue([]);
    setError(null);
    setStage("preparing");
    let acquired: LocalMedia = { tracks: [], warning: null };
    try {
      // Must run first, directly from the tap (user-gesture requirement).
      acquired = await acquireLocalMedia();
      const data = await studyRoomService.getToken(mode);
      if (cancelledRef.current) {
        acquired.tracks.forEach((t) => t.stop());
        return;
      }
      setMedia(acquired);
      setSession(data);
      setStage("connected");
      if (invitedRoom) setParams({}, { replace: true });
    } catch (err) {
      acquired.tracks.forEach((t) => t.stop());
      if (cancelledRef.current) return;
      const status = (err as { status?: number }).status;
      console.error("[StudyTogether] token request failed:", err);
      setError(
        status === 404 || status === 409 || status === 429
          ? (err as Error).message
          : "Could not start the study room. Please close and reopen the app, then try again.",
      );
      if (status === 404 && invitedRoom) setParams({}, { replace: true });
      setStage("idle");
      void loadInvites();
    }
  };

  const dismiss = async (roomId: string) => {
    setInvites((list) => list.filter((i) => i.room_id !== roomId));
    if (roomId === invitedRoom) setParams({}, { replace: true });
    await studyRoomService.dismissInvite(roomId).catch(() => {});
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

      // Session is over: ask the user to rate whoever they studied with.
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
      else if (reason === DisconnectReason.ROOM_DELETED) leave("The study room was closed.");
      else leave(`Connection to the video server was lost (${DisconnectReason[reason] ?? reason}). Tap Join to reconnect.`);
    },
    [leave],
  );

  const handleError = useCallback(
    (e: Error) => {
      console.error("[LiveKit]", e);
      // LiveKit's own max_participants check (two people took the last seat at once).
      if (/full|max/i.test(e.message)) leave(`Room is full (${STUDY_ROOM_CAPACITY}/${STUDY_ROOM_CAPACITY}).`);
      else leave(`Could not connect to the video server: ${e.message}`);
    },
    [leave],
  );

  const handleMediaFailure = useCallback((failure?: unknown) => {
    console.warn("[LiveKit] media device failure:", failure);
  }, []);

  const handleEnd = useCallback(() => leave(), [leave]);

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
        className="-mx-4 -mt-4 flex h-[calc(100%+1rem)] min-h-0 flex-col bg-surface-primary"
      >
        <ConnectedRoom session={session} media={media} onEnd={handleEnd} onFail={leave} onPartnerSeen={trackPartner} />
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

  // An invite link (bot button) for a room that isn't in the polled list yet.
  const linkInvite: StudyInvite | null =
    invitedRoom && !invites.some((i) => i.room_id === invitedRoom)
      ? { room_id: invitedRoom, from_id: 0, from_name: "", from_photo_url: null, ts: 0, participants: 0, max_participants: STUDY_ROOM_CAPACITY }
      : null;
  const shownInvites = linkInvite ? [linkInvite, ...invites] : invites;

  return (
    <div className="flex min-h-[calc(100vh-8.5rem)] flex-col items-center justify-center bg-surface-primary px-4 py-6">
      <div className="mb-5 flex h-24 w-24 items-center justify-center rounded-[2rem] border border-gold/40 bg-surface-elevated shadow-accent-lg">
        <Icon name="users" size={46} strokeWidth={1.5} className="text-accent" />
      </div>
      <h1 className="text-3xl font-extrabold text-content-primary">Study Together</h1>
      <p className="mt-2 max-w-xs text-center text-sm text-content-muted">
        Study on video with 2–{STUDY_ROOM_CAPACITY} students. Start a room and invite friends, or join an open one.
      </p>

      {shownInvites.length > 0 && (
        <div className="mt-6 w-full max-w-xs space-y-2" aria-label="Study room invites">
          {shownInvites.map((inv) => (
            <InviteCard
              key={inv.room_id}
              invite={inv}
              onJoin={() => start({ roomId: inv.room_id })}
              onDismiss={() => dismiss(inv.room_id)}
            />
          ))}
        </div>
      )}

      {error && (
        <div className="mt-6 max-w-xs rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-center text-xs text-danger">
          {error}
        </div>
      )}

      <div className="mt-8 flex w-full max-w-xs flex-col gap-2">
        <Button
          fullWidth
          onClick={() => start({ newRoom: true })}
          leftIcon={<Icon name="plus" size={18} strokeWidth={2.25} />}
          className="h-14 rounded-2xl text-base"
        >
          Start a Study Room
        </Button>
        <Button
          fullWidth
          variant="secondary"
          onClick={() => start({ quickMatch: true })}
          leftIcon={<Icon name="globe" size={18} />}
          className="h-12 rounded-2xl"
        >
          Join an Open Room
        </Button>
      </div>
      <p className="mt-3 max-w-xs text-center text-[11px] text-content-faint">
        New rooms are private — only friends you invite can join. Open rooms match you with other students.
      </p>

      <RoomChatPreview onStart={() => start({ newRoom: true })} />

      <PostCallModal partners={ratingQueue} onClose={closeRating} />
    </div>
  );
}

function InviteCard({
  invite,
  onJoin,
  onDismiss,
}: {
  invite: StudyInvite;
  onJoin: () => void;
  onDismiss: () => void;
}) {
  const fromLink = invite.from_id === 0;
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex items-center gap-3 rounded-2xl border border-gold/50 bg-gold-soft/40 p-3"
    >
      {fromLink ? (
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-accent text-white">
          <Icon name="users" size={18} />
        </span>
      ) : (
        <Avatar name={invite.from_name} photoUrl={invite.from_photo_url} size="sm" />
      )}
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-semibold text-content-primary">
          {fromLink ? "You're invited to a Study Room" : `${invite.from_name} invited you`}
        </p>
        {!fromLink && (
          <p className="text-[11px] text-content-muted">
            {invite.participants}/{invite.max_participants} studying now
          </p>
        )}
      </div>
      <Button size="sm" onClick={onJoin} className="shrink-0">
        Join
      </Button>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss invite"
        className="shrink-0 rounded-lg p-1 text-content-faint hover:text-content-primary"
      >
        <Icon name="close" size={16} />
      </button>
    </motion.div>
  );
}

/* ------------------------------------------------------------------ */
/* In-room UI (must be rendered inside <LiveKitRoom>)                  */
/* ------------------------------------------------------------------ */

interface SystemNote {
  id: string;
  text: string;
  timestamp: number;
}

function gridClass(count: number): string {
  if (count <= 1) return "grid-cols-1 grid-rows-1";
  if (count === 2) return "grid-cols-1 grid-rows-2";
  if (count <= 4) return "grid-cols-2 grid-rows-2";
  return "grid-cols-3 auto-rows-fr";
}

/** Expanded chat: the video sits above the chat drawer, tiles side by side in one row. */
const STRIP_GRID = "grid-flow-col auto-cols-fr grid-rows-1";

function ConnectedRoom({
  session,
  media,
  onEnd,
  onFail,
  onPartnerSeen,
}: {
  session: StudySession;
  media: LocalMedia;
  onEnd: () => void;
  onFail: (reason: string) => void;
  onPartnerSeen: (partner: CallPartner) => void;
}) {
  const room = useRoomContext();
  const connectionState = useConnectionState();
  const publishedRef = useRef(false);
  const showToast = useToastStore((s) => s.show);
  const capacity = session.max_participants || STUDY_ROOM_CAPACITY;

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

  // Remember every partner (by Telegram ID) so we can offer rating after the session.
  const myTelegramId = telegramIdFromIdentity(session.identity);
  useEffect(() => {
    for (const p of remoteParticipants) {
      const telegramId = telegramIdFromIdentity(p.identity);
      // Skip unknown identities and our own account joined from another device.
      if (telegramId === null || telegramId === myTelegramId) continue;
      onPartnerSeen({ telegramId, name: p.name || `User #${telegramId}`, photoUrl: participantPhotoUrl(p) });
    }
  }, [remoteParticipants, myTelegramId, onPartnerSeen]);

  // "Bekzod joined the room" / "… left the room" — LiveKit delivers these
  // participant events to everyone in the room over its signaling socket.
  const [notes, setNotes] = useState<SystemNote[]>([]);
  useEffect(() => {
    const note = (p: Participant, verb: "joined" | "left") => {
      const name = p.name || "A student";
      const text = `${name} ${verb} the room`;
      setNotes((list) => [...list, { id: `${p.identity}-${verb}-${Date.now()}`, text, timestamp: Date.now() }]);
      showToast({ type: verb === "joined" ? "success" : "info", title: text, duration: 2500 });
    };
    const onJoin = (p: RemoteParticipant) => note(p, "joined");
    const onLeft = (p: RemoteParticipant) => note(p, "left");
    room.on(RoomEvent.ParticipantConnected, onJoin);
    room.on(RoomEvent.ParticipantDisconnected, onLeft);
    return () => {
      room.off(RoomEvent.ParticipantConnected, onJoin);
      room.off(RoomEvent.ParticipantDisconnected, onLeft);
    };
  }, [room, showToast]);

  const { localParticipant, isMicrophoneEnabled, isCameraEnabled } = useLocalParticipant();

  const cameraTracks = useTracks([{ source: Track.Source.Camera, withPlaceholder: true }], {
    onlySubscribed: false,
  });
  // You first, then everyone else in join order.
  const tiles = [...cameraTracks].sort((a, b) => Number(b.participant.isLocal) - Number(a.participant.isLocal));

  const [deviceError, setDeviceError] = useState<string | null>(media.warning);
  const [inviteOpen, setInviteOpen] = useState(false);
  // Compact: chat docked beside (desktop) / below (mobile) the video grid.
  // Expanded: chat becomes a tall bottom drawer (~55% of the room area) and the
  // video stays visible above it, shrunk to one row of tiles.
  const [chatExpanded, setChatExpanded] = useState(false);
  const toggleChat = useCallback(() => setChatExpanded((v) => !v), []);
  useEffect(() => {
    if (!chatExpanded) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setChatExpanded(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [chatExpanded]);

  const isLive = connectionState === ConnectionState.Connected;
  const participantCount = remoteParticipants.length + 1;
  const isFull = participantCount >= capacity;
  const inRoomIds = useMemo(
    () => new Set(remoteParticipants.map((p) => telegramIdFromIdentity(p.identity)).filter((id): id is number => id !== null)),
    [remoteParticipants],
  );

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

  return (
    <>
      {/* Header */}
      <div className="flex items-center justify-between gap-2 border-b border-border bg-surface-elevated px-4 py-3">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className={`h-2 w-2 shrink-0 rounded-full ${
              isLive && remoteParticipants.length > 0 ? "animate-pulse bg-success" : isLive ? "bg-warning" : "bg-danger"
            }`}
          />
          <p className="truncate text-sm font-bold text-content-primary">Study Room</p>
          <span
            className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
              isFull ? "bg-gold-soft text-gold" : "bg-surface-subtle text-content-muted"
            }`}
            aria-label={`${participantCount} of ${capacity} participants`}
          >
            {participantCount}/{capacity}
          </span>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setInviteOpen(true)}
            disabled={isFull || !isLive}
            leftIcon={<Icon name="user-plus" size={14} />}
            title={isFull ? `Room is full (${capacity}/${capacity})` : undefined}
          >
            {isFull ? `Room is full (${capacity}/${capacity})` : "Invite Friends"}
          </Button>
          <button onClick={onEnd} className="text-xs font-semibold text-danger">
            Leave
          </button>
        </div>
      </div>

      <div className={`flex min-h-0 flex-1 flex-col ${chatExpanded ? "" : "md:flex-row"}`}>
        {/* Stage: video grid + controls. Keeps the top ~45% while the chat is expanded. */}
        <div
          className={`flex min-h-0 min-w-0 flex-col ${chatExpanded ? "flex-[45_1_0%]" : "flex-1"}`}
          data-testid="room-stage"
        >
          {/* Video grid: 1 → full, 2 → stacked, 3-4 → 2×2 */}
          <div className="relative min-h-0 flex-1 overflow-hidden bg-black">
            <div className={`grid h-full w-full gap-1 ${chatExpanded ? STRIP_GRID : gridClass(tiles.length)}`}>
              {tiles.map((t) => (
                <ParticipantTile
                  key={`${t.participant.identity}-${t.source}`}
                  trackRef={t}
                  isLocal={t.participant.isLocal}
                  localCameraOn={isCameraEnabled}
                  localName={session.name}
                />
              ))}
            </div>

            {tiles.length <= 1 && !chatExpanded && (
              <div className="pointer-events-none absolute inset-x-0 bottom-12 flex justify-center px-4">
                <div className="pointer-events-auto flex items-center gap-2 rounded-2xl bg-black/70 px-4 py-2.5 text-xs text-white backdrop-blur">
                  {connectionState === ConnectionState.Connected ? (
                    <>
                      <span>Waiting for others to join…</span>
                      <button type="button" onClick={() => setInviteOpen(true)} className="font-semibold text-gold">
                        Invite Friends
                      </button>
                    </>
                  ) : connectionState === ConnectionState.Reconnecting ? (
                    "Reconnecting..."
                  ) : (
                    "Connecting..."
                  )}
                </div>
              </div>
            )}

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
          <div
            className={`flex shrink-0 items-center justify-center gap-3 border-t border-border bg-surface-elevated px-4 ${
              chatExpanded ? "py-2" : "py-3"
            }`}
          >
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
            <button onClick={onEnd} aria-label="Leave room" className="rounded-full bg-danger p-3 text-white">
              <Icon name="phone-off" size={20} />
            </button>
          </div>
        </div>

        <RoomChatPanel
          session={session}
          notes={notes}
          isLive={isLive}
          expanded={chatExpanded}
          onToggleExpanded={toggleChat}
        />
      </div>

      <InviteFriendsModal
        isOpen={inviteOpen}
        onClose={() => setInviteOpen(false)}
        roomId={session.room}
        inRoomIds={inRoomIds}
        isFull={isFull}
        capacity={capacity}
      />
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Room chat (LiveKit reliable data channel — room participants only)   */
/* ------------------------------------------------------------------ */

const CHAT_MAX_LENGTH = 500;
/** Show the character counter once the draft gets close to the limit. */
const CHAT_COUNTER_FROM = 400;

function formatChatTime(ts: number): string {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

/**
 * Messages travel over LiveKit's reliable data channel, so only people in the
 * room receive them and the sender is the LiveKit-authenticated participant
 * (name/photo come from the server-signed token, not from the message).
 * Nothing is stored: someone who joins later sees messages from then on.
 */
function RoomChatPanel({
  session,
  notes,
  isLive,
  expanded,
  onToggleExpanded,
}: {
  session: StudySession;
  notes: SystemNote[];
  isLive: boolean;
  expanded: boolean;
  onToggleExpanded: () => void;
}) {
  const { chatMessages, send, isSending } = useChat();
  const [input, setInput] = useState("");
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const feed = useMemo(
    () =>
      [
        ...chatMessages.map((m) => ({ kind: "chat" as const, id: m.id, timestamp: m.timestamp, msg: m })),
        ...notes.map((n) => ({ kind: "note" as const, id: n.id, timestamp: n.timestamp, text: n.text })),
      ].sort((a, b) => a.timestamp - b.timestamp),
    [chatMessages, notes],
  );
  const messageCount = chatMessages.length;

  // Scroll only the list — scrollIntoView would also scroll the page and push
  // the room header (counter / Invite / Leave) out of view.
  useEffect(() => {
    const box = listRef.current;
    if (box) box.scrollTo({ top: box.scrollHeight, behavior: "smooth" });
  }, [feed.length, expanded]);

  const sendMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed || !isLive || isSending) return;
    setInput("");
    try {
      await send(trimmed.slice(0, CHAT_MAX_LENGTH));
    } catch (e) {
      console.warn("[LiveKit] chat send failed:", e);
      setInput(trimmed);
    }
    inputRef.current?.focus();
  };

  const remaining = CHAT_MAX_LENGTH - input.length;

  return (
    <section
      aria-label="Room chat"
      data-testid="room-chat"
      data-expanded={expanded}
      className={`flex min-h-0 min-w-0 flex-col border-border bg-surface-elevated ${
        expanded
          ? "flex-[55_1_0%] rounded-t-2xl border-t shadow-[0_-8px_24px_rgba(0,0,0,0.12)]"
          : "h-60 shrink-0 border-t md:h-auto md:w-80 md:border-l md:border-t-0 lg:w-96"
      }`}
    >
      <div className="flex items-center justify-between gap-2 border-b border-border px-3 py-2">
        <div className="flex min-w-0 items-center gap-2">
          <Icon name="chat" size={16} className="shrink-0 text-accent" />
          <h2 className="text-sm font-bold text-content-primary">Room chat</h2>
          {messageCount > 0 && (
            <span className="rounded-full bg-surface-subtle px-1.5 py-0.5 text-[10px] font-semibold text-content-muted">
              {messageCount}
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={onToggleExpanded}
          aria-pressed={expanded}
          aria-label={expanded ? "Collapse chat" : "Expand chat"}
          title={expanded ? "Collapse chat (Esc)" : "Expand chat"}
          className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-content-muted hover:bg-surface-subtle hover:text-content-primary"
        >
          <Icon name={expanded ? "minimize" : "maximize"} size={14} />
          <span className="hidden sm:inline">{expanded ? "Collapse" : "Expand"}</span>
        </button>
      </div>

      <div ref={listRef} className="min-h-0 flex-1 space-y-2 overflow-y-auto px-3 py-2" aria-live="polite">
        {feed.length === 0 && (
          <p className="pt-4 text-center text-xs text-content-muted">
            Say hi! Messages are visible to everyone in the room.
          </p>
        )}
        {feed.map((item) => {
          if (item.kind === "note") {
            return (
              <p key={item.id} className="text-center text-[11px] italic text-content-faint">
                {item.text}
              </p>
            );
          }
          const msg = item.msg;
          const from = msg.from;
          const isMe = from?.identity === session.identity;
          const name = isMe ? session.name || "You" : from?.name || "Student";
          return (
            <div key={item.id} className={`flex items-start gap-2 ${isMe ? "flex-row-reverse" : ""}`} data-testid="chat-message">
              <Avatar name={name} photoUrl={from ? participantPhotoUrl(from) : null} size="xs" />
              <div className={`flex min-w-0 max-w-[80%] flex-col ${isMe ? "items-end" : "items-start"}`}>
                <div className="flex items-baseline gap-1.5 text-[11px]">
                  <span className={`truncate font-semibold ${isMe ? "text-accent" : "text-content-primary"}`}>
                    {isMe ? "You" : name}
                  </span>
                  <time className="shrink-0 text-content-faint" dateTime={new Date(msg.timestamp).toISOString()}>
                    {formatChatTime(msg.timestamp)}
                  </time>
                </div>
                <p
                  className={`mt-0.5 max-w-full whitespace-pre-wrap rounded-2xl px-3 py-1.5 text-sm [overflow-wrap:anywhere] ${
                    isMe ? "rounded-tr-sm bg-accent text-white" : "rounded-tl-sm bg-surface-subtle text-content-primary"
                  }`}
                >
                  {/* Other clients are untrusted: enforce the limit on receive too. */}
                  {msg.message.slice(0, CHAT_MAX_LENGTH)}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      <form
        className="flex items-center gap-2 border-t border-border p-2"
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage();
        }}
      >
        <div className="relative flex-1">
          <input
            ref={inputRef}
            value={input}
            maxLength={CHAT_MAX_LENGTH}
            onChange={(e) => setInput(e.target.value)}
            placeholder={isLive ? "Type a message..." : "Connecting..."}
            disabled={!isLive}
            aria-label="Chat message"
            className={`w-full rounded-full bg-surface-subtle py-2 pl-3 text-sm text-content-primary placeholder:text-content-muted ${
              input.length >= CHAT_COUNTER_FROM ? "pr-14" : "pr-3"
            }`}
          />
          {input.length >= CHAT_COUNTER_FROM && (
            <span
              className={`pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] font-semibold ${
                remaining <= 20 ? "text-danger" : "text-content-faint"
              }`}
              aria-live="polite"
            >
              {input.length}/{CHAT_MAX_LENGTH}
            </span>
          )}
        </div>
        <Button
          type="submit"
          disabled={!isLive || isSending || !input.trim()}
          className="h-9 w-9 rounded-full p-0"
          aria-label="Send message"
        >
          <Icon name="send" size={16} />
        </Button>
      </form>
    </section>
  );
}

/**
 * Landing-page preview of the room chat. Chat is room-only (LiveKit data
 * channel), so here it is shown locked until the user is inside a room.
 */
function RoomChatPreview({ onStart }: { onStart: () => void }) {
  return (
    <section
      aria-label="Room chat preview"
      data-testid="room-chat-preview"
      className="mt-8 flex h-64 w-full max-w-sm flex-col overflow-hidden rounded-2xl border border-border bg-surface-elevated"
    >
      <div className="flex items-center justify-between gap-2 border-b border-border px-3 py-2">
        <div className="flex min-w-0 items-center gap-2">
          <Icon name="chat" size={16} className="shrink-0 text-accent" />
          <h2 className="text-sm font-bold text-content-primary">Room chat</h2>
        </div>
        <span className="flex items-center gap-1 rounded-full bg-surface-subtle px-2 py-0.5 text-[10px] font-semibold text-content-muted">
          <Icon name="lock" size={11} />
          Room only
        </span>
      </div>

      <div className="relative min-h-0 flex-1 overflow-hidden px-3 py-3">
        {/* Faded sample bubbles hint at what the chat looks like. */}
        <div className="space-y-2 opacity-40 blur-[1px]" aria-hidden="true">
          <div className="flex items-start gap-2">
            <div className="h-6 w-6 shrink-0 rounded-full bg-surface-subtle" />
            <div className="h-7 w-40 rounded-2xl rounded-tl-sm bg-surface-subtle" />
          </div>
          <div className="flex flex-row-reverse items-start gap-2">
            <div className="h-6 w-6 shrink-0 rounded-full bg-accent/40" />
            <div className="h-7 w-28 rounded-2xl rounded-tr-sm bg-accent/40" />
          </div>
          <div className="flex items-start gap-2">
            <div className="h-6 w-6 shrink-0 rounded-full bg-surface-subtle" />
            <div className="h-7 w-48 rounded-2xl rounded-tl-sm bg-surface-subtle" />
          </div>
        </div>
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-surface-elevated/60 px-4 text-center">
          <Icon name="lock" size={18} className="text-content-muted" />
          <p className="mt-1 text-sm font-semibold text-content-primary">Join a room to chat</p>
          <p className="mt-0.5 text-[11px] text-content-muted">Messages are visible only to the students in your room.</p>
          <button type="button" onClick={onStart} className="mt-2 text-xs font-semibold text-accent hover:underline">
            Start a Study Room
          </button>
        </div>
      </div>

      <div className="mt-auto flex items-center gap-2 border-t border-border p-2">
        <input
          disabled
          placeholder="Join a room to chat"
          aria-label="Chat message (join a room to chat)"
          className="w-full flex-1 cursor-not-allowed rounded-full bg-surface-subtle px-3 py-2 text-sm placeholder:text-content-muted"
        />
        <Button type="button" disabled className="h-9 w-9 rounded-full p-0" aria-label="Send message (join a room first)">
          <Icon name="send" size={16} />
        </Button>
      </div>
    </section>
  );
}

function ParticipantTile({
  trackRef,
  isLocal,
  localCameraOn,
  localName,
}: {
  trackRef: TrackReferenceOrPlaceholder;
  isLocal: boolean;
  localCameraOn: boolean;
  localName: string;
}) {
  const name = isLocal ? `${localName} (you)` : trackRef.participant.name || trackRef.participant.identity;
  const hasVideo =
    isTrackReference(trackRef) && !trackRef.publication.isMuted && (!isLocal || localCameraOn);
  const speaking = trackRef.participant.isSpeaking;

  return (
    <div
      className={`relative h-full w-full overflow-hidden bg-neutral-900 ring-inset transition-shadow ${
        speaking ? "ring-2 ring-gold" : ""
      }`}
      data-testid="participant-tile"
    >
      {hasVideo && isTrackReference(trackRef) ? (
        <VideoTrack trackRef={trackRef} className={`h-full w-full object-cover ${isLocal ? "-scale-x-100" : ""}`} />
      ) : (
        <div className="flex h-full w-full flex-col items-center justify-center gap-2 text-white/80">
          <Avatar name={name} photoUrl={participantPhotoUrl(trackRef.participant)} size="lg" />
          <Icon name="video-off" size={18} />
        </div>
      )}
      <span className="absolute bottom-2 left-2 flex max-w-[85%] items-center gap-1 truncate rounded-md bg-black/60 px-2 py-0.5 text-xs text-white">
        {!trackRef.participant.isMicrophoneEnabled && <Icon name="mic-off" size={12} className="shrink-0 text-danger" />}
        <span className="truncate">{name}</span>
      </span>
    </div>
  );
}

type InviteState = "sending" | "sent" | "sent-in-app" | "error";

function InviteFriendsModal({
  isOpen,
  onClose,
  roomId,
  inRoomIds,
  isFull,
  capacity,
}: {
  isOpen: boolean;
  onClose: () => void;
  roomId: string;
  inRoomIds: Set<number>;
  isFull: boolean;
  capacity: number;
}) {
  const showToast = useToastStore((s) => s.show);
  const [friends, setFriends] = useState<Friend[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [states, setStates] = useState<Record<number, InviteState>>({});

  useEffect(() => {
    if (!isOpen) return;
    setLoadError(false);
    socialService
      .listFriends()
      .then(setFriends)
      .catch(() => setLoadError(true));
  }, [isOpen]);

  const invite = async (friend: Friend) => {
    const id = friend.user.telegram_id;
    setStates((s) => ({ ...s, [id]: "sending" }));
    try {
      const res = await studyRoomService.invite(roomId, id);
      setStates((s) => ({ ...s, [id]: res.notified ? "sent" : "sent-in-app" }));
      showToast({
        type: res.notified ? "success" : "warning",
        title: res.notified ? res.message : "Invite saved — Telegram message not delivered",
        message: res.notified
          ? `${friend.user.display_name} got a Telegram message with a Join button.`
          : `${friend.user.display_name} hasn't started @${TELEGRAM_BOT_USERNAME} (or blocked it). They'll see the invite inside UniPrism.`,
        duration: res.notified ? 3000 : 6000,
      });
    } catch (e) {
      setStates((s) => ({ ...s, [id]: "error" }));
      showToast({ type: "error", title: "Could not send invite", message: (e as Error).message });
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Invite Friends"
      description={isFull ? `Room is full (${capacity}/${capacity})` : "They'll get a Telegram message with a Join button."}
      size="sm"
    >
      {friends === null && !loadError ? (
        <div className="space-y-2">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-14 w-full rounded-xl" />
          ))}
        </div>
      ) : loadError ? (
        <p className="py-6 text-center text-sm text-danger">Could not load your friends.</p>
      ) : friends && friends.length === 0 ? (
        <div className="py-6 text-center">
          <Icon name="users" size={28} className="mx-auto text-content-faint" />
          <p className="mt-2 text-sm font-semibold text-content-primary">No friends yet</p>
          <p className="mt-1 text-xs text-content-muted">
            Only accepted friends can be invited. Add friends by QR code, or accept pending requests on the Friends page.
          </p>
        </div>
      ) : (
        <ul className="max-h-[50vh] space-y-2 overflow-y-auto">
          {friends?.map((f) => {
            const id = f.user.telegram_id;
            const here = inRoomIds.has(id);
            const state = states[id];
            return (
              <li key={id} className="flex items-center gap-3 rounded-xl border border-border bg-surface-subtle p-2.5">
                <Avatar name={f.user.display_name} photoUrl={f.user.photo_url} size="sm" />
                <p className="min-w-0 flex-1 truncate text-sm font-semibold text-content-primary">{f.user.display_name}</p>
                {here ? (
                  <span className="text-xs font-semibold text-success">In room</span>
                ) : (
                  <Button
                    size="sm"
                    variant={state === "sent" || state === "sent-in-app" ? "secondary" : "primary"}
                    isLoading={state === "sending"}
                    disabled={isFull || state === "sent" || state === "sent-in-app"}
                    onClick={() => invite(f)}
                    title={state === "sent-in-app" ? "Telegram message not delivered — invite shown in the app" : undefined}
                  >
                    {state === "sent" ? "Invited" : state === "sent-in-app" ? "Invited (in app)" : "Invite"}
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </Modal>
  );
}
