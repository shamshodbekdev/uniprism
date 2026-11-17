interface SkeletonProps {
  className?: string;
  variant?: "text" | "card" | "circle" | "button";
}

export function Skeleton({ className = "", variant = "text" }: SkeletonProps) {
  const base = "animate-pulse bg-border";

  const variants = {
    text: "h-4 rounded-md",
    card: "h-24 rounded-2xl",
    circle: "rounded-full",
    button: "h-11 rounded-xl",
  };

  return <div className={`${base} ${variants[variant]} ${className}`} />;
}

// Convenience: whole card skeleton
export function CardSkeleton() {
  return (
    <div className="rounded-2xl border border-border bg-surface-elevated p-4">
      <Skeleton className="h-3 w-1/3" />
      <Skeleton className="mt-3 h-2" />
      <Skeleton className="mt-2 h-2 w-5/6" />
      <Skeleton className="mt-2 h-2 w-4/6" />
    </div>
  );
}

export function ListSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="flex items-center gap-3 rounded-2xl border border-border bg-surface-elevated p-4"
        >
          <Skeleton variant="circle" className="h-12 w-12" />
          <div className="flex-1">
            <Skeleton className="h-3 w-1/2" />
            <Skeleton className="mt-2 h-2 w-1/3" />
          </div>
        </div>
      ))}
    </div>
  );
}
