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

export function PlusIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

export function MinusIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M5 12h14" />
    </svg>
  );
}

export function CloseIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M18 6L6 18M6 6l12 12" />
    </svg>
  );
}

export function CheckIcon({ size = 24, strokeWidth = 2.5, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M5 13l4 4L19 7" />
    </svg>
  );
}

export function SearchIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="11" cy="11" r="7" />
      <path d="M21 21l-4.3-4.3" />
    </svg>
  );
}

export function FilterIcon({ size = 24, strokeWidth = 2, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 6h18M6 12h12M10 18h4" />
    </svg>
  );
}

export function EditIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.12 2.12 0 013 3L7 19l-4 1 1-4 12.5-12.5z" />
    </svg>
  );
}

export function DeleteIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2" />
      <path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6" />
      <path d="M10 11v6M14 11v6" />
    </svg>
  );
}

export function ShareIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="18" cy="5" r="3" />
      <circle cx="6" cy="12" r="3" />
      <circle cx="18" cy="19" r="3" />
      <path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4" />
    </svg>
  );
}

export function CopyIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <rect x="9" y="9" width="12" height="12" rx="2" />
      <path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1" />
    </svg>
  );
}

export function SendIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M22 2L11 13" />
      <path d="M22 2l-7 20-4-9-9-4 20-7z" />
    </svg>
  );
}

export function HeartIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M20.8 4.6a5.5 5.5 0 00-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 10-7.8 7.8l1.1 1L12 21l7.7-7.7 1.1-1a5.5 5.5 0 000-7.8z" />
    </svg>
  );
}

export function BookmarkIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2v16z" />
    </svg>
  );
}