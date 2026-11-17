import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";

import { Icon } from "@/components/icons";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  isLoading?: boolean;
  fullWidth?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
}

const VARIANTS: Record<Variant, string> = {
  primary: "bg-accent-gradient text-white shadow-accent hover:opacity-90",
  secondary:
    "border border-border bg-surface-elevated text-content-primary hover:bg-surface-subtle",
  ghost:
    "bg-transparent text-content-muted hover:bg-surface-subtle hover:text-content-primary",
  danger: "bg-danger text-white hover:opacity-90",
};

const SIZES: Record<Size, string> = {
  sm: "h-9 gap-1.5 px-3 text-xs",
  md: "h-11 gap-2 px-5 text-sm",
  lg: "h-13 gap-2.5 px-6 text-base",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      variant = "primary",
      size = "md",
      isLoading = false,
      fullWidth = false,
      leftIcon,
      rightIcon,
      className = "",
      children,
      disabled,
      ...rest
    },
    ref,
  ) {
    return (
      <button
        ref={ref}
        disabled={disabled || isLoading}
        className={`inline-flex items-center justify-center rounded-xl font-semibold transition-all active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 ${VARIANTS[variant]} ${SIZES[size]} ${fullWidth ? "w-full" : ""} ${className}`}
        {...rest}
      >
        {isLoading ? (
          <span
            className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"
            aria-hidden
          />
        ) : (
          leftIcon
        )}
        {children}
        {!isLoading && rightIcon}
      </button>
    );
  },
);

// Convenience: Button with icon shortcut
export function IconButton({
  icon,
  label,
  ...rest
}: Omit<ButtonProps, "children" | "leftIcon" | "rightIcon"> & {
  icon: Parameters<typeof Icon>[0]["name"];
  label: string;
}) {
  return (
    <Button aria-label={label} {...rest}>
      <Icon name={icon} size={16} strokeWidth={2} />
    </Button>
  );
}
