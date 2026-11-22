import { useEffect, useRef } from "react";

import type { TranscriptTurn } from "@/lib/unispeak";

interface TranscriptViewProps {
  turns: TranscriptTurn[];
  aiName: string;
  /** Keep the newest line in view (live sessions). */
  follow?: boolean;
  emptyText?: string;
}

export function TranscriptView({ turns, aiName, follow = false, emptyText }: TranscriptViewProps) {
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (follow) endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns, follow]);

  if (turns.length === 0) {
    return (
      <p className="py-6 text-center text-xs text-content-faint">
        {emptyText ?? "The conversation will appear here as you talk."}
      </p>
    );
  }
  return (
    <div className="space-y-2">
      {turns.map((t, i) => (
        <div key={i} className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}>
          <div
            className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
              t.role === "user"
                ? "rounded-br-sm bg-accent text-white"
                : "rounded-bl-sm border border-border bg-surface-elevated text-content-primary"
            }`}
          >
            {t.role === "model" && (
              <span className="mb-0.5 block text-[10px] font-semibold uppercase tracking-wider text-content-faint">
                {aiName}
              </span>
            )}
            {t.text.trim()}
          </div>
        </div>
      ))}
      <div ref={endRef} />
    </div>
  );
}
