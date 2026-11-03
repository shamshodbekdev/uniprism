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

export function HomeIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 10.5L12 3l9 7.5" />
      <path d="M5 9.5V20a1 1 0 001 1h4v-6h4v6h4a1 1 0 001-1V9.5" />
    </svg>
  );
}

export function EssayIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z" />
      <path d="M14 3v5h5" />
      <path d="M9 13h6M9 17h4" />
    </svg>
  );
}

export function MatchIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1.5" fill="currentColor" />
    </svg>
  );
}

export function ChatIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z" />
    </svg>
  );
}

export function ProfileIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8" />
    </svg>
  );
}

export function WalletIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 7a2 2 0 012-2h12a2 2 0 012 2v1" />
      <path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5" />
      <circle cx="17" cy="13" r="1.25" fill="currentColor" />
    </svg>
  );
}

export function ShopIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 7l1.5-3h15L21 7" />
      <path d="M3 7v12a2 2 0 002 2h14a2 2 0 002-2V7" />
      <path d="M9 11a3 3 0 006 0" />
    </svg>
  );
}