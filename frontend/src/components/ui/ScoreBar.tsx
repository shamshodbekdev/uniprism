import { motion } from "framer-motion";

import { Icon, type IconName } from "@/components/icons";

interface ScoreBarProps {
  label: string;
  score: number;
  weight?: number;
  icon?: IconName;
}

export function ScoreBar({ label, score, weight, icon }: ScoreBarProps) {
  const getColor = (s: number) => {
    if (s >= 85) return "bg-success";
    if (s >= 70) return "bg-gold";
    if (s >= 55) return "bg-warning";
    return "bg-danger";
  };

  const getIconColor = (s: number) => {
    if (s >= 85) return "text-success";
    if (s >= 70) return "text-gold";
    if (s >= 55) return "text-warning";
    return "text-danger";
  };

  return (
    <div>
      <div className="flex items-center justify-between text-xs">
        <span className="flex items-center gap-1.5 text-content-muted">
          {icon && (
            <Icon
              name={icon}
              size={14}
              strokeWidth={1.75}
              className={getIconColor(score)}
            />
          )}
          <span>{label}</span>
          {weight && <span className="text-content-faint">({weight}%)</span>}
        </span>
        <span className="font-bold text-content-primary">{score}</span>
      </div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-border">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${score}%` }}
          transition={{ duration: 0.6, ease: "easeOut" }}
          className={`h-full rounded-full ${getColor(score)}`}
        />
      </div>
    </div>
  );
}