import type { IconProps } from "./types";

const baseProps = {
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
  focusable: false,
};

export function ScholarshipIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M22 10L12 5 2 10l10 5 10-5z" />
      <path d="M6 12v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5" />
      <path d="M22 10v6" />
    </svg>
  );
}

export function DeadlineIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M3 10h18M8 3v4M16 3v4" />
      <circle cx="12" cy="15" r="1.25" fill="currentColor" />
    </svg>
  );
}

export function InterviewIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0014 0" />
      <path d="M12 18v3M8 21h8" />
    </svg>
  );
}

export function ActivityIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M6 4h12v16l-6-4-6 4V4z" />
    </svg>
  );
}

export function PortfolioIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="6" width="18" height="14" rx="2" />
      <path d="M9 6V4a2 2 0 012-2h2a2 2 0 012 2v2" />
      <path d="M3 12h18" />
    </svg>
  );
}

export function QuizIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M13 3L4 14h7l-1 7 9-11h-7l1-7z" />
    </svg>
  );
}

export function AIIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
      <circle cx="12" cy="12" r="3.5" />
    </svg>
  );
}