/**
 * Audio plumbing for UniSpeak live sessions (Gemini Live).
 *
 * - MicCapture: microphone -> 16 kHz mono PCM16 chunks (~100 ms) via an AudioWorklet.
 * - PcmPlayer:  24 kHz mono PCM16 chunks -> gapless playback, cancellable on barge-in.
 *
 * Both share one AudioContext that must be created inside the user's tap
 * (iOS / Telegram WebViews only start audio from a user gesture).
 */

export const INPUT_SAMPLE_RATE = 16_000;
export const OUTPUT_SAMPLE_RATE = 24_000;
const CHUNK_SAMPLES = 1_600; // 100 ms at 16 kHz = 3200 bytes per WebSocket frame
const MIC_TIMEOUT_MS = 15_000;

// Runs on the audio thread. `sampleRate` is the context's native rate (often 48 kHz);
// we low-pass by averaging and decimate to 16 kHz, then pack little-endian PCM16.
const WORKLET_SOURCE = `
class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / ${INPUT_SAMPLE_RATE};
    this.buf = new Int16Array(${CHUNK_SAMPLES});
    this.len = 0; this.acc = 0; this.cnt = 0; this.pos = 0; this.sq = 0; this.n = 0;
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      const s = ch[i];
      this.acc += s; this.cnt++; this.sq += s * s; this.n++;
      this.pos += 1;
      if (this.pos >= this.ratio) {
        this.pos -= this.ratio;
        let v = this.acc / this.cnt;
        v = v > 1 ? 1 : v < -1 ? -1 : v;
        this.buf[this.len++] = v < 0 ? v * 0x8000 : v * 0x7fff;
        this.acc = 0; this.cnt = 0;
        if (this.len === this.buf.length) {
          const level = Math.sqrt(this.sq / this.n);
          this.port.postMessage({ pcm: this.buf.buffer, level }, [this.buf.buffer]);
          this.buf = new Int16Array(${CHUNK_SAMPLES});
          this.len = 0; this.sq = 0; this.n = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("pcm-capture", PcmCaptureProcessor);
`;

export class MicError extends Error {
  constructor(
    message: string,
    readonly kind: "unsupported" | "denied" | "not_found" | "timeout" | "busy",
  ) {
    super(message);
  }
}

/** Create the shared AudioContext. Call synchronously inside the click handler. */
export function createAudioContext(): AudioContext {
  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) throw new MicError("Audio is not supported in this browser.", "unsupported");
  const ctx = new Ctor();
  void ctx.resume();
  return ctx;
}

/** Ask for the microphone (with a timeout: some Telegram WebViews never answer). */
export async function requestMicrophone(): Promise<MediaStream> {
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
    throw new MicError(
      "This Telegram app doesn't allow microphone access. Open UniPrism in Telegram on your phone.",
      "unsupported",
    );
  }
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([
      navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      }),
      new Promise<never>((_, reject) => {
        timer = setTimeout(
          () => reject(new MicError("Microphone permission didn't respond. Try again.", "timeout")),
          MIC_TIMEOUT_MS,
        );
      }),
    ]);
  } catch (err) {
    if (err instanceof MicError) throw err;
    const name = err && typeof err === "object" && "name" in err ? String(err.name) : "";
    if (name === "NotAllowedError" || name === "SecurityError") {
      throw new MicError("Microphone access was denied. Allow it in Telegram/system settings.", "denied");
    }
    if (name === "NotFoundError") throw new MicError("No microphone found.", "not_found");
    throw new MicError("The microphone is busy. Close other apps using it and try again.", "busy");
  } finally {
    clearTimeout(timer);
  }
}

export class MicCapture {
  private node: AudioWorkletNode | null = null;
  private source: MediaStreamAudioSourceNode | null = null;
  private sink: GainNode | null = null;

  constructor(
    private readonly ctx: AudioContext,
    private readonly stream: MediaStream,
    private readonly onChunk: (pcm: ArrayBuffer, level: number) => void,
  ) {}

  async start(): Promise<void> {
    const url = URL.createObjectURL(new Blob([WORKLET_SOURCE], { type: "application/javascript" }));
    try {
      await this.ctx.audioWorklet.addModule(url);
    } finally {
      URL.revokeObjectURL(url);
    }
    this.source = this.ctx.createMediaStreamSource(this.stream);
    this.node = new AudioWorkletNode(this.ctx, "pcm-capture");
    this.node.port.onmessage = (e: MessageEvent<{ pcm: ArrayBuffer; level: number }>) =>
      this.onChunk(e.data.pcm, e.data.level);
    // The worklet must be connected to run; route it through a silent gain node.
    this.sink = this.ctx.createGain();
    this.sink.gain.value = 0;
    this.source.connect(this.node);
    this.node.connect(this.sink);
    this.sink.connect(this.ctx.destination);
  }

  stop(): void {
    this.node?.port.close();
    this.source?.disconnect();
    this.node?.disconnect();
    this.sink?.disconnect();
    this.stream.getTracks().forEach((t) => t.stop());
    this.node = this.source = this.sink = null;
  }
}

export class PcmPlayer {
  private nextStart = 0;
  private sources = new Set<AudioBufferSourceNode>();
  private readonly out: GainNode;
  private readonly analyser: AnalyserNode;
  private readonly samples: Float32Array<ArrayBuffer>;

  constructor(private readonly ctx: AudioContext) {
    // sources -> out -> analyser -> speakers; the analyser drives the avatar's mouth.
    this.out = ctx.createGain();
    this.analyser = ctx.createAnalyser();
    this.analyser.fftSize = 512;
    this.samples = new Float32Array(this.analyser.fftSize);
    this.out.connect(this.analyser);
    this.analyser.connect(ctx.destination);
  }

  /** Loudness of what is playing right now, 0..1 (RMS, boosted for speech). */
  level(): number {
    if (!this.isPlaying) return 0;
    this.analyser.getFloatTimeDomainData(this.samples);
    let sum = 0;
    for (let i = 0; i < this.samples.length; i++) sum += this.samples[i] * this.samples[i];
    return Math.min(1, Math.sqrt(sum / this.samples.length) * 5);
  }

  /** Queue one chunk of 24 kHz PCM16 right after what is already queued. */
  play(chunk: ArrayBuffer): void {
    const samples = new Int16Array(chunk, 0, Math.floor(chunk.byteLength / 2));
    if (samples.length === 0) return;
    const buffer = this.ctx.createBuffer(1, samples.length, OUTPUT_SAMPLE_RATE);
    const channel = buffer.getChannelData(0);
    for (let i = 0; i < samples.length; i++) channel[i] = samples[i] / 0x8000;

    const src = this.ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.out);
    // Small lead-in so the first chunk of a turn doesn't start mid-click.
    const start = Math.max(this.nextStart, this.ctx.currentTime + 0.05);
    src.start(start);
    this.nextStart = start + buffer.duration;
    this.sources.add(src);
    src.onended = () => this.sources.delete(src);
  }

  /** True while queued model audio is still playing. */
  get isPlaying(): boolean {
    return this.ctx.currentTime < this.nextStart;
  }

  /** Drop everything queued (the user started talking over the model). */
  flush(): void {
    this.sources.forEach((s) => {
      try {
        s.stop();
      } catch {
        /* already stopped */
      }
    });
    this.sources.clear();
    this.nextStart = 0;
  }
}
