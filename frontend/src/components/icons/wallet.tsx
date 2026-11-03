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

export function CoinIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5.5" />
      <path d="M12 9v6M10 10.5h3a1.5 1.5 0 010 3h-3M10 13.5h3" />
    </svg>
  );
}

export function PurchaseIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <circle cx="9" cy="20" r="1.5" />
      <circle cx="18" cy="20" r="1.5" />
      <path d="M2 3h3l2.7 12.4a2 2 0 002 1.6h8.6a2 2 0 002-1.5L22 8H6" />
    </svg>
  );
}

export function TransactionIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M3 8h14l-4-4" />
      <path d="M21 16H7l4 4" />
    </svg>
  );
}

export function EarnIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 19V5" />
      <path d="M5 12l7-7 7 7" />
    </svg>
  );
}

export function SpendIcon({ size = 24, strokeWidth = 1.75, ...rest }: IconProps) {
  return (
    <svg {...baseProps} width={size} height={size} strokeWidth={strokeWidth} {...rest}>
      <path d="M12 5v14" />
      <path d="M19 12l-7 7-7-7" />
    </svg>
  );
}