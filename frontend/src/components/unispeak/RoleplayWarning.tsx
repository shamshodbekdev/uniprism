import { Icon } from "@/components/icons";

/** Heads-up for personas that use harsh roleplay language. */
export function RoleplayWarning({ text, className = "" }: { text: string; className?: string }) {
  return (
    <div
      role="note"
      className={`flex gap-2 rounded-xl border border-warning/40 bg-warning/10 p-2.5 text-xs text-content-primary ${className}`}
    >
      <Icon name="warning" size={16} className="shrink-0 text-warning" />
      <span>{text}</span>
    </div>
  );
}
