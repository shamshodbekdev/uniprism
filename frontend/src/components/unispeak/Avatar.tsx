import { useEffect, useRef } from "react";
import { motion } from "framer-motion";

import type { Emotion, Gender } from "@/lib/unispeak";

interface Look {
  face: string;
  glow: string;
  brow: number; // degrees: + = inner ends down (angry), - = inner ends up (worried)
  browY: number;
  mouth: number; // curve: + smile, - frown
  cheeks: number; // opacity
  eyes: "dot" | "smile" | "wide" | "glare" | "tired";
}

const LOOKS: Record<Emotion, Look> = {
  neutral: { face: "#F1CFAE", glow: "rgba(198,93,59,0.35)", brow: 0, browY: 0, mouth: 4, cheeks: 0, eyes: "dot" },
  happy: { face: "#F8D49A", glow: "rgba(245,158,11,0.45)", brow: -4, browY: -3, mouth: 16, cheeks: 0.7, eyes: "smile" },
  passionate: { face: "#FBBF7C", glow: "rgba(234,88,12,0.5)", brow: -8, browY: -6, mouth: 13, cheeks: 0.55, eyes: "wide" },
  angry: { face: "#F28479", glow: "rgba(220,38,38,0.55)", brow: 22, browY: 4, mouth: -11, cheeks: 0.4, eyes: "glare" },
  frustrated: { face: "#E3CDB8", glow: "rgba(107,107,107,0.35)", brow: -18, browY: -1, mouth: -5, cheeks: 0, eyes: "tired" },
};

const HAIR = "#3B2A20";

interface AvatarProps {
  emotion: Emotion;
  gender?: Gender;
  /** Examiners and officers wear glasses. */
  glasses?: boolean;
  /** Current AI voice loudness 0..1; read each animation frame for lip-sync. */
  getLevel?: () => number;
  speaking?: boolean;
  size?: number;
  className?: string;
}

function Eye({ cx, kind }: { cx: number; kind: Look["eyes"] }) {
  const cy = 92;
  switch (kind) {
    case "smile":
      return <path d={`M${cx - 7} ${cy + 2} Q${cx} ${cy - 7} ${cx + 7} ${cy + 2}`} stroke="#2B1D16" strokeWidth={3.5} fill="none" strokeLinecap="round" />;
    case "wide":
      return (
        <g>
          <ellipse cx={cx} cy={cy} rx={7.5} ry={8.5} fill="#fff" />
          <circle cx={cx} cy={cy + 1} r={4.6} fill="#2B1D16" />
          <circle cx={cx + 1.8} cy={cy - 1.4} r={1.7} fill="#fff" />
        </g>
      );
    case "glare":
      return (
        <g>
          <ellipse cx={cx} cy={cy + 1} rx={5.5} ry={4.5} fill="#2B1D16" />
          <circle cx={cx + 1.4} cy={cy} r={1.2} fill="#fff" />
        </g>
      );
    case "tired":
      return (
        <g>
          <ellipse cx={cx} cy={cy + 2} rx={5.5} ry={4} fill="#2B1D16" />
          <path d={`M${cx - 7.5} ${cy} L${cx + 7.5} ${cy}`} stroke="#B89A80" strokeWidth={4} strokeLinecap="round" />
        </g>
      );
    default:
      return (
        <g>
          <ellipse cx={cx} cy={cy} rx={5} ry={6} fill="#2B1D16" />
          <circle cx={cx + 1.5} cy={cy - 1.8} r={1.4} fill="#fff" />
        </g>
      );
  }
}

/**
 * A friendly cartoon face that shows the AI's mood: warm and smiling when
 * happy, glowing orange when passionate, red with angled brows when angry,
 * pale and worried when frustrated. The mouth opens with the AI's voice.
 */
export function Avatar({
  emotion,
  gender = "female",
  glasses = false,
  getLevel,
  speaking = false,
  size = 160,
  className = "",
}: AvatarProps) {
  const look = LOOKS[emotion] ?? LOOKS.neutral;
  const mouthRef = useRef<SVGEllipseElement>(null);

  // Lip-sync without React re-renders: set the mouth opening every frame.
  useEffect(() => {
    if (!getLevel) return;
    let frame = 0;
    let smoothed = 0;
    const tick = () => {
      smoothed = smoothed * 0.6 + getLevel() * 0.4;
      const el = mouthRef.current;
      if (el) {
        el.setAttribute("ry", (smoothed * 11).toFixed(2));
        el.setAttribute("opacity", smoothed > 0.04 ? "1" : "0");
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [getLevel]);

  const body =
    emotion === "angry"
      ? { x: [0, -2.5, 2.5, -1.5, 1.5, 0], transition: { duration: 0.5, repeat: Infinity, repeatDelay: 1.6 } }
      : emotion === "frustrated"
        ? { rotate: [0, -3, 0, 3, 0], transition: { duration: 4, repeat: Infinity, ease: "easeInOut" as const } }
        : emotion === "passionate"
          ? { scale: [1, 1.04, 1], transition: { duration: 0.9, repeat: Infinity } }
          : emotion === "happy"
            ? { y: [0, -4, 0], transition: { duration: 1.6, repeat: Infinity, ease: "easeInOut" as const } }
            : { y: 0, x: 0, rotate: 0, scale: 1 };

  const mouthCurve = `M82 128 Q100 ${128 + look.mouth} 118 128`;

  return (
    <div className={`relative ${className}`} style={{ width: size, height: size }} role="img" aria-label={`AI speaker, ${emotion}`}>
      {/* Mood glow; pulses while the AI talks. */}
      <motion.div
        className="absolute inset-0 rounded-full blur-xl"
        animate={{ backgroundColor: look.glow, scale: speaking ? [1, 1.12, 1] : 1, opacity: speaking ? 1 : 0.7 }}
        transition={{ backgroundColor: { duration: 0.6 }, scale: { duration: 1.1, repeat: speaking ? Infinity : 0 } }}
      />
      <motion.svg viewBox="0 0 200 200" className="relative h-full w-full" animate={body}>
        {/* Hair behind the head */}
        {gender === "female" && <path d="M44 104 C40 46 70 26 100 26 C130 26 160 46 156 104 L160 150 C150 160 138 150 136 140 L64 140 C62 150 50 160 40 150 Z" fill={HAIR} />}

        {/* Neck + shoulders */}
        <path d="M60 196 C62 168 80 158 100 158 C120 158 138 168 140 196 Z" fill="#3F4A5A" />
        <rect x="90" y="140" width="20" height="22" rx="8" fill="#E2B693" />

        {/* Face; colour shifts with mood */}
        <motion.ellipse cx="100" cy="100" rx="52" ry="56" animate={{ fill: look.face }} transition={{ duration: 0.6 }} />
        {/* Ears */}
        <motion.ellipse cx="49" cy="102" rx="7" ry="11" animate={{ fill: look.face }} transition={{ duration: 0.6 }} />
        <motion.ellipse cx="151" cy="102" rx="7" ry="11" animate={{ fill: look.face }} transition={{ duration: 0.6 }} />

        {/* Hair on top */}
        {gender === "female" ? (
          <path d="M50 92 C52 56 76 40 100 40 C126 40 150 58 150 92 C136 74 112 64 94 64 C78 70 62 78 50 92 Z" fill={HAIR} />
        ) : (
          <path d="M50 88 C48 54 74 38 102 40 C132 42 154 58 150 90 C142 74 128 64 110 62 C90 60 66 66 50 88 Z" fill={HAIR} />
        )}

        {/* Cheeks */}
        <motion.ellipse cx="70" cy="114" rx="9" ry="5.5" fill="#F28B8B" animate={{ opacity: look.cheeks }} />
        <motion.ellipse cx="130" cy="114" rx="9" ry="5.5" fill="#F28B8B" animate={{ opacity: look.cheeks }} />

        {/* Eyes */}
        <Eye cx={80} kind={look.eyes} />
        <Eye cx={120} kind={look.eyes} />

        {/* Brows rotate about their centres: + lowers the inner ends (angry), - raises them (worried) */}
        <motion.g animate={{ y: look.browY }} transition={{ type: "spring", stiffness: 200, damping: 15 }}>
          <motion.line x1="70" y1="78" x2="90" y2="78" stroke={HAIR} strokeWidth="4" strokeLinecap="round" animate={{ rotate: look.brow }} />
          <motion.line x1="110" y1="78" x2="130" y2="78" stroke={HAIR} strokeWidth="4" strokeLinecap="round" animate={{ rotate: -look.brow }} />
        </motion.g>

        {/* Glasses for examiners / officers */}
        {glasses && (
          <g stroke="#2B2B2B" strokeWidth="2.5" fill="rgba(255,255,255,0.15)">
            <rect x="66" y="82" width="28" height="20" rx="7" />
            <rect x="106" y="82" width="28" height="20" rx="7" />
            <path d="M94 90 L106 90" fill="none" />
          </g>
        )}

        {/* Mouth: curve morphs with mood; the dark opening follows the voice. */}
        <motion.path d={mouthCurve} animate={{ d: mouthCurve }} stroke="#7A2E2E" strokeWidth="4" fill="none" strokeLinecap="round" />
        <ellipse ref={mouthRef} cx="100" cy={130 + look.mouth / 3} rx="10" ry="0" fill="#5B1F1F" opacity="0" />

        {/* Mood extras */}
        {emotion === "angry" && (
          <motion.g stroke="#B91C1C" strokeWidth="3.5" strokeLinecap="round" fill="none" animate={{ scale: [1, 1.2, 1] }} transition={{ duration: 0.8, repeat: Infinity }}>
            <path d="M142 42 Q148 48 142 54" />
            <path d="M158 42 Q152 48 158 54" />
            <path d="M144 40 Q150 46 156 40" />
            <path d="M144 56 Q150 50 156 56" />
          </motion.g>
        )}
        {emotion === "frustrated" && (
          <motion.path d="M152 70 C147 80 149 86 154 86 C159 86 160 80 152 70 Z" fill="#E8A33D" animate={{ y: [0, 6, 0], opacity: [1, 0.6, 1] }} transition={{ duration: 2.2, repeat: Infinity }} />
        )}
        {(emotion === "happy" || emotion === "passionate") && (
          <motion.g fill={emotion === "happy" ? "#F59E0B" : "#EA580C"} animate={{ opacity: [0.2, 1, 0.2], rotate: [0, 20, 0] }} transition={{ duration: 1.8, repeat: Infinity }}>
            <path d="M160 32 L163 41 L172 44 L163 47 L160 56 L157 47 L148 44 L157 41 Z" />
            <path d="M38 52 L40 57 L45 59 L40 61 L38 66 L36 61 L31 59 L36 57 Z" />
          </motion.g>
        )}
      </motion.svg>
    </div>
  );
}
