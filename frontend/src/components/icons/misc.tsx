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

export function ArrowLeftIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M19 12H5M12 19l-7-7 7-7" />
    </svg>
  );
}

export function ArrowRightIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M5 12h14M12 5l7 7-7 7" />
    </svg>
  );
}

export function ArrowUpIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 19V5M5 12l7-7 7 7" />
    </svg>
  );
}

export function ArrowDownIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 5v14M19 12l-7 7-7-7" />
    </svg>
  );
}

export function ChevronLeftIcon({ size = 24, strokeWidth = 2.25, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M15 18l-6-6 6-6" />
    </svg>
  );
}

export function ChevronRightIcon({ size = 24, strokeWidth = 2.25, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M9 18l6-6-6-6" />
    </svg>
  );
}

export function ChevronDownIcon({ size = 24, strokeWidth = 2.25, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M6 9l6 6 6-6" />
    </svg>
  );
}

export function ChevronUpIcon({ size = 24, strokeWidth = 2.25, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M18 15l-6-6-6 6" />
    </svg>
  );
}

export function MenuIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 6h18M3 12h18M3 18h18" />
    </svg>
  );
}

export function SettingsIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 11-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 11-2.83-2.83l.06-.06A1.65 1.65 0 004.6 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 112.83-2.83l.06.06A1.65 1.65 0 009 4.6a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 112.83 2.83l-.06.06A1.65 1.65 0 0019.4 9V9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z" />
    </svg>
  );
}

export function MoonIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z" />
    </svg>
  );
}

export function SunIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </svg>
  );
}

export function LogoutIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" />
      <path d="M16 17l5-5-5-5M21 12H9" />
    </svg>
  );
}

export function BellIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M18 8a6 6 0 00-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.7 21a2 2 0 01-3.4 0" />
    </svg>
  );
}

export function GlobeIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a14 14 0 010 18M12 3a14 14 0 000 18" />
    </svg>
  );
}

export function LockIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="4" y="11" width="16" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 118 0v4" />
    </svg>
  );
}

export function UserIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8" />
    </svg>
  );
}

export function UsersIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6" />
      <path d="M16 11.5a3.5 3.5 0 10-1-6.9" />
      <path d="M21 20c0-2.5-1.6-4.6-3.8-5.5" />
    </svg>
  );
}

export function SparklesIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 3l1.5 4.5L18 9l-4.5 1.5L12 15l-1.5-4.5L6 9l4.5-1.5L12 3z" />
      <path d="M19 15l.7 2.1 2.1.7-2.1.7L19 20.6l-.7-2.1-2.1-.7 2.1-.7L19 15z" />
    </svg>
  );
}

export function FlameIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M8.5 14.5A2.5 2.5 0 0011 17c1.4 0 2.5-1.1 2.5-2.5 0-.6-.2-1.1-.5-1.5.5-.4 1-.9 1-2 0-1.5-1.5-3-2.5-4 0 1.5-.5 2.5-1.5 3.5-1 1-1.5 2-1.5 3.5 0 .5.1 1 .5 1.5z" />
      <path d="M12 22c4.4 0 8-3.6 8-8 0-4-3-7-5-9-.5.5-1 1.5-1 2.5-1-1-2-2-3-3.5-1 1.5-2 2.5-3 3.5 0-1-.5-2-1-2.5-2 2-5 5-5 9 0 4.4 3.6 8 8 8z" />
    </svg>
  );
}

export function TargetIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1.5" fill="currentColor" />
    </svg>
  );
}

export function ClockIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

export function CalendarIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M3 10h18M8 3v4M16 3v4" />
    </svg>
  );
}

export function PlayIcon({ size = 24, ...rest }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="currentColor"
      aria-hidden
      focusable={false}
      {...rest}
    >
      <path d="M8 5v14l11-7z" />
    </svg>
  );
}

export function PauseIcon({ size = 24, ...rest }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="currentColor"
      aria-hidden
      focusable={false}
      {...rest}
    >
      <rect x="6" y="5" width="4" height="14" rx="1" />
      <rect x="14" y="5" width="4" height="14" rx="1" />
    </svg>
  );
}

export function MicIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0014 0" />
      <path d="M12 18v3M8 21h8" />
    </svg>
  );
}

export function MicOffIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 3l18 18" />
      <path d="M9 9v2a3 3 0 004.5 2.6" />
      <path d="M15 9.3V6a3 3 0 00-5.9-.7" />
      <path d="M5 11a7 7 0 0011 5.7M19 11a7 7 0 01-.5 2.5" />
      <path d="M12 18v3M8 21h8" />
    </svg>
  );
}

export function VideoIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="2" y="6" width="14" height="12" rx="2" />
      <path d="M22 8l-6 4 6 4V8z" />
    </svg>
  );
}

export function VideoOffIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 3l18 18" />
      <path d="M16 16v2a2 2 0 01-2 2H4a2 2 0 01-2-2V8a2 2 0 012-2h2" />
      <path d="M10 6h4a2 2 0 012 2v2M22 8l-6 4 6 4V8z" />
    </svg>
  );
}

export function PhoneIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M22 16.9v3a2 2 0 01-2.2 2 19.8 19.8 0 01-8.6-3.1 19.5 19.5 0 01-6-6A19.8 19.8 0 012.1 4.2 2 2 0 014.1 2h3a2 2 0 012 1.7c.1.9.3 1.8.6 2.7a2 2 0 01-.4 2.1L8 9.7a16 16 0 006 6l1.2-1.2a2 2 0 012.1-.4c.9.3 1.8.5 2.7.6a2 2 0 011.7 2z" />
    </svg>
  );
}

export function PhoneOffIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 3l18 18" />
      <path d="M22 16.9v3a2 2 0 01-2.2 2 19.8 19.8 0 01-8.6-3.1 19.5 19.5 0 01-6-6A19.8 19.8 0 012.1 4.2 2 2 0 014.1 2h3a2 2 0 012 1.7c.1.9.3 1.8.6 2.7a2 2 0 01-.4 2.1L8 9.7a16 16 0 006 6l1.2-1.2a2 2 0 012.1-.4c.9.3 1.8.5 2.7.6a2 2 0 011.7 2z" />
    </svg>
  );
}
export function GiftIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="8" width="18" height="4" rx="1" />
      <path d="M12 8v13" />
      <path d="M19 12v7a2 2 0 01-2 2H7a2 2 0 01-2-2v-7" />
      <path d="M7.5 8a2.5 2.5 0 010-5C11 3 12 8 12 8s1-5 4.5-5a2.5 2.5 0 010 5" />
    </svg>
  );
}

export function LinkIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71" />
      <path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71" />
    </svg>
  );
}

export function HelpIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.6 9.2a2.5 2.5 0 014.86.83c0 1.67-2.46 2.3-2.46 3.47" />
      <path d="M12 16.8h.01" />
    </svg>
  );
}

export function ShieldIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6L12 3z" />
      <path d="M9 12l2 2 4-4" />
    </svg>
  );
}

export function MonitorIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="4" width="18" height="12" rx="2" />
      <path d="M8 20h8M12 16v4" />
    </svg>
  );
}

export function MailIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="M3.5 6.5l8.5 6 8.5-6" />
    </svg>
  );
}

export function FileTextIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8l-5-5z" />
      <path d="M14 3v5h5M9 13h6M9 17h4" />
    </svg>
  );
}

export function ExternalLinkIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M14 4h6v6M20 4l-9 9" />
      <path d="M18 14v4a2 2 0 01-2 2H6a2 2 0 01-2-2V8a2 2 0 012-2h4" />
    </svg>
  );
}

export function AtSignIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="4" />
      <path d="M16 8v5a3 3 0 006 0v-1a10 10 0 10-3.92 7.94" />
    </svg>
  );
}

export function EraserIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M7 21l-4.3-4.3a1 1 0 010-1.4l10-10a1 1 0 011.4 0l5.6 5.6a1 1 0 010 1.4L11 21" />
      <path d="M22 21H7M5.5 12.5l6 6" />
    </svg>
  );
}

export function QrCodeIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <path d="M6.5 6.5h.01M17.5 6.5h.01M6.5 17.5h.01" />
      <path d="M14 14h3v3h-3zM20 14v.01M14 20h.01M17 20h4v-3" />
    </svg>
  );
}

export function ScanIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 8V6a3 3 0 013-3h2M16 3h2a3 3 0 013 3v2M21 16v2a3 3 0 01-3 3h-2M8 21H6a3 3 0 01-3-3v-2" />
      <path d="M7 12h10" />
    </svg>
  );
}

export function MaximizeIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7" />
    </svg>
  );
}

export function MinimizeIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7" />
    </svg>
  );
}

export function PlaneIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M17.8 19.2L16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z" />
    </svg>
  );
}

export function AwardIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="8" r="6" />
      <path d="M15.5 13.2L17 22l-5-3-5 3 1.5-8.8" />
    </svg>
  );
}

export function HeadphonesIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 18v-6a9 9 0 0118 0v6" />
      <path d="M21 19a2 2 0 01-2 2h-1a2 2 0 01-2-2v-3a2 2 0 012-2h3zM3 19a2 2 0 002 2h1a2 2 0 002-2v-3a2 2 0 00-2-2H3z" />
    </svg>
  );
}

export function HistoryIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 12a9 9 0 109-9 9.75 9.75 0 00-6.74 2.74L3 8" />
      <path d="M3 3v5h5M12 7v5l4 2" />
    </svg>
  );
}

export function CrownIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5L3 8z" />
      <path d="M5 19h14" />
    </svg>
  );
}
