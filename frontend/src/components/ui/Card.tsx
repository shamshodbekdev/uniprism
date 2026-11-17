import { forwardRef, type HTMLAttributes, type ReactNode } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  variant?: "default" | "glow" | "elevated" | "subtle";
  padding?: "none" | "sm" | "md" | "lg";
  asButton?: boolean;
}

const VARIANTS: Record<NonNullable<CardProps["variant"]>, string> = {
  default: "border-border bg-surface-elevated shadow-sm",
  glow: "border-accent/30 bg-accent-soft shadow-accent",
  elevated: "border-border bg-surface-elevated shadow-lg",
  subtle: "border-border bg-surface-subtle",
};

const PADDINGS: Record<NonNullable<CardProps["padding"]>, string> = {
  none: "p-0",
  sm: "p-3",
  md: "p-4",
  lg: "p-5",
};

export const Card = forwardRef<HTMLDivElement, CardProps>(function Card(
  {
    children,
    variant = "default",
    padding = "md",
    className = "",
    asButton,
    ...rest
  },
  ref,
) {
  return (
    <div
      ref={ref}
      role={asButton ? "button" : undefined}
      tabIndex={asButton ? 0 : undefined}
      className={`rounded-2xl border ${VARIANTS[variant]} ${PADDINGS[padding]} transition-colors ${className}`}
      {...rest}
    >
      {children}
    </div>
  );
});

// Section header inside a card
interface CardHeaderProps {
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
}

export function CardHeader({
  icon,
  title,
  description,
  action,
}: CardHeaderProps) {
  return (
    <div className="flex items-start justify-between gap-3">
      <div className="flex items-start gap-2 flex-1 min-w-0">
        {icon && (
          <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center text-accent">
            {icon}
          </span>
        )}
        <div className="flex-1 min-w-0">
          <h2 className="text-sm font-semibold text-content-primary">
            {title}
          </h2>
          {description && (
            <p className="mt-0.5 text-xs text-content-muted">{description}</p>
          )}
        </div>
      </div>
      {action}
    </div>
  );
}
