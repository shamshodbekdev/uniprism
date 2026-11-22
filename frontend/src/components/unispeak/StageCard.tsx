import { useState } from "react";
import { motion } from "framer-motion";

import { Icon } from "@/components/icons";
import { stageImageUrl, type StageCard as StageCardData } from "@/lib/unispeak";

/** The exam task the candidate sees on screen: cue card, topic, picture or statement. */
export function StageCard({ card }: { card: StageCardData }) {
  return (
    <motion.div
      key={`${card.kind}:${card.title}`}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="overflow-hidden rounded-2xl border-2 border-accent/30 bg-surface-elevated shadow-sm"
    >
      <div className="flex items-center gap-1.5 border-b border-border bg-accent-soft px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-accent">
        <Icon name={card.kind === "picture" ? "scan" : "file-text"} size={12} />
        {LABELS[card.kind]}
      </div>
      <div className="p-3.5">
        {card.kind === "picture" ? <Picture card={card} /> : null}
        {card.kind === "statement" ? <Statement card={card} /> : null}
        {card.kind === "cue_card" || card.kind === "topic" ? <Task card={card} /> : null}
      </div>
    </motion.div>
  );
}

const LABELS: Record<StageCardData["kind"], string> = {
  cue_card: "Task card",
  topic: "Your topic",
  picture: "Describe the picture",
  statement: "Discuss the statement",
};

function Task({ card }: { card: StageCardData }) {
  return (
    <>
      <p className="text-[15px] font-bold leading-snug text-content-primary">{card.title}</p>
      {card.intro && <p className="mt-2 text-sm font-medium text-content-muted">{card.intro}</p>}
      <ul className="mt-1 space-y-1">
        {card.bullets?.map((b) => (
          <li key={b} className="flex gap-2 text-sm leading-snug text-content-primary">
            <span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />
            {b}
          </li>
        ))}
      </ul>
    </>
  );
}

function Picture({ card }: { card: StageCardData }) {
  const [failed, setFailed] = useState(false);
  return (
    <>
      <p className="mb-2 text-sm font-semibold text-content-primary">{card.title}</p>
      {card.image && !failed ? (
        <img
          src={stageImageUrl(card.image)}
          alt={card.title}
          onError={() => setFailed(true)}
          className="aspect-[4/3] w-full rounded-xl bg-surface-subtle object-cover"
        />
      ) : (
        <div className="flex aspect-[4/3] w-full items-center justify-center rounded-xl bg-surface-subtle text-xs text-content-faint">
          Picture unavailable: describe a scene like “{card.title}”.
        </div>
      )}
    </>
  );
}

function Statement({ card }: { card: StageCardData }) {
  return (
    <>
      <p className="text-[15px] font-bold leading-snug text-content-primary">“{card.title}”</p>
      <p className="mt-1 text-xs text-content-muted">Talk about both sides, then give your opinion.</p>
      <div className="mt-3 grid grid-cols-2 gap-2">
        <Column title="Advantages" tone="text-success" items={card.pros ?? []} />
        <Column title="Disadvantages" tone="text-danger" items={card.cons ?? []} />
      </div>
    </>
  );
}

function Column({ title, tone, items }: { title: string; tone: string; items: string[] }) {
  return (
    <div className="rounded-xl bg-surface-subtle p-2.5">
      <p className={`mb-1 text-[11px] font-bold uppercase tracking-wider ${tone}`}>{title}</p>
      <ul className="space-y-1">
        {items.map((item) => (
          <li key={item} className="text-xs leading-snug text-content-primary">
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
