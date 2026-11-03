import { Icon } from "@/components/icons";

interface RatingBadgeProps {
  average: number;
  count?: number;
  size?: "sm" | "md" | "lg";
  variant?: "filled" | "outline";
}

const SIZES = {
  sm: "text-[10px] px-1.5 py-0.5 gap-0.5",
  md: "text-xs px-2 py-0.5 gap-1",
  lg: "text-sm px-2.5 py-1 gap-1",
};

const ICON_SIZES = {
  sm: 10,
  md: 12,
  lg: 14,
};

export function RatingBadge({
  average,
  count,
  size = "md",
  variant = "filled",
}: RatingBadgeProps) {
  const colorStyles =
    variant === "filled"
      ? "bg-gold-soft text-gold"
      : "border border-gold/40 bg-transparent text-gold";

  return (
    <span
      className={`inline-flex items-center rounded-full font-medium ${colorStyles} ${SIZES[size]}`}
    >
      <Icon
        name="star-filled"
        size={ICON_SIZES[size]}
        className="text-gold"
      />
      <span className="font-bold">{average.toFixed(1)}</span>
      {count !== undefined && (
        <span className="text-current/70" style={{ opacity: 0.7 }}>
          ({count})
        </span>
      )}
    </span>
  );
}