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

export function FriendIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6" />
      <path d="M16 11.5a3.5 3.5 0 10-1-6.9" />
      <path d="M21 20c0-2.5-1.6-4.6-3.8-5.5" />
    </svg>
  );
}

export function StarIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 2.5l3 6.3 6.9 1-5 4.9 1.2 6.9L12 18.5l-6.1 3.1L7.1 14.7l-5-4.9 6.9-1L12 2.5z" />
    </svg>
  );
}

export function StarFilledIcon({ size = 24, ...rest }: IconProps) {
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
      <path d="M12 2.5l3 6.3 6.9 1-5 4.9 1.2 6.9L12 18.5l-6.1 3.1L7.1 14.7l-5-4.9 6.9-1L12 2.5z" />
    </svg>
  );
}

export function OnlineIcon({ size = 12, ...rest }: IconProps) {
  return (
    <svg
      viewBox="0 0 12 12"
      width={size}
      height={size}
      fill="currentColor"
      aria-hidden
      focusable={false}
      {...rest}
    >
      <circle cx="6" cy="6" r="6" />
    </svg>
  );
}
/** Double check — "read" receipt. */
export function CheckDoubleIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M2 12.5l4.5 4.5L15 8.5" />
      <path d="M11.5 16l1 1L21 8.5" />
    </svg>
  );
}

export function UserPlusIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6" />
      <path d="M19 8v6M16 11h6" />
    </svg>
  );
}

export function UserCheckIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6" />
      <path d="M16 11.5l2 2 4-4" />
    </svg>
  );
}

export function InboxIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 13l2.5-7.5A2 2 0 017.4 4h9.2a2 2 0 011.9 1.5L21 13" />
      <path d="M3 13v5a2 2 0 002 2h14a2 2 0 002-2v-5h-5l-1.5 2.5h-5L8 13H3z" />
    </svg>
  );
}
