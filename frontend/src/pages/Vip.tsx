import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Skeleton";
import { Icon, type IconName } from "@/components/icons";
import { ROUTES } from "@/lib/constants";
import { formatSom } from "@/lib/format";
import { telegram } from "@/lib/telegram";
import { MENTOR_SCENARIO } from "@/lib/unispeak";
import { vipService, type VipCueCard, type VipMaterials, type VipStatus } from "@/services/vipService";
import { PLAN_DAYS, PLAN_PRICES } from "@/types/payment";
import type { SampleEssayDetail } from "@/types/sampleEssay";

function fmtDate(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function Feature({
  icon,
  title,
  text,
  locked,
  children,
}: {
  icon: IconName;
  title: string;
  text: string;
  locked: boolean;
  children?: React.ReactNode;
}) {
  return (
    <Card className="flex gap-3">
      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-600 to-fuchsia-600 text-white">
        <Icon name={locked ? "lock" : icon} size={20} />
      </span>
      <div className="min-w-0 flex-1">
        <h3 className="text-sm font-semibold text-content-primary">{title}</h3>
        <p className="mt-0.5 text-xs leading-relaxed text-content-muted">{text}</p>
        {!locked && children && <div className="mt-2">{children}</div>}
      </div>
    </Card>
  );
}

function CueCardItem({ card }: { card: VipCueCard }) {
  return (
    <details className="group rounded-2xl border border-border bg-surface-elevated p-4">
      <summary className="flex cursor-pointer list-none items-start justify-between gap-2 text-sm font-semibold text-content-primary">
        <span>{card.topic}</span>
        <Icon name="chevron-down" size={16} className="mt-0.5 shrink-0 text-content-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="mt-3 space-y-3 text-xs leading-relaxed text-content-muted">
        <div>
          <p className="font-semibold text-content-primary">You should say:</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {card.points.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
          <p className="mt-1">{card.explain}</p>
        </div>
        <div>
          <p className="font-semibold text-content-primary">Band 7+ plan</p>
          <ol className="mt-1 list-decimal space-y-0.5 pl-4">
            {card.plan.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ol>
        </div>
        <div>
          <p className="font-semibold text-content-primary">Useful phrases</p>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {card.phrases.map((p) => (
              <span key={p} className="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] text-accent">
                {p}
              </span>
            ))}
          </div>
        </div>
        <div>
          <p className="font-semibold text-content-primary">Part 3 questions</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {card.part3.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
      </div>
    </details>
  );
}

function EssayItem({ id, title, meta }: { id: number; title: string; meta: string }) {
  const [essay, setEssay] = useState<SampleEssayDetail | null>(null);
  const [failed, setFailed] = useState(false);
  const load = () => {
    if (essay || failed) return;
    vipService.essay(id).then(setEssay).catch(() => setFailed(true));
  };
  return (
    <details className="group rounded-2xl border border-border bg-surface-elevated p-4" onToggle={load}>
      <summary className="flex cursor-pointer list-none items-start justify-between gap-2">
        <span>
          <span className="block text-sm font-semibold text-content-primary">{title}</span>
          <span className="block text-[11px] text-content-faint">{meta}</span>
        </span>
        <Icon name="chevron-down" size={16} className="mt-0.5 shrink-0 text-content-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="mt-3 whitespace-pre-line text-xs leading-relaxed text-content-muted">
        {essay ? (
          <>
            {essay.content}
            {essay.analysis && (
              <p className="mt-3 rounded-xl bg-surface-subtle p-3">
                <b className="text-content-primary">Why it works: </b>
                {essay.analysis}
              </p>
            )}
          </>
        ) : failed ? (
          "Could not load this essay. Try again later."
        ) : (
          <Skeleton className="h-20 w-full rounded-xl" />
        )}
      </div>
    </details>
  );
}

export default function Vip() {
  const navigate = useNavigate();
  const [status, setStatus] = useState<VipStatus | null>(null);
  const [materials, setMaterials] = useState<VipMaterials | null>(null);

  useEffect(() => {
    vipService
      .status()
      .then((s) => {
        setStatus(s);
        if (s.is_vip) void vipService.materials().then(setMaterials).catch(() => undefined);
      })
      .catch(() => setStatus(null));
  }, []);

  const vip = status?.is_vip === true;
  const mentorPath = `${ROUTES.UNISPEAK}/daily?v=${status?.mentor_scenario ?? MENTOR_SCENARIO}`;

  return (
    <div className="space-y-4 pb-8">
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-violet-600 to-fuchsia-600 p-5 text-white shadow-lg"
      >
        <div className="absolute -right-8 -top-8 h-32 w-32 rounded-full bg-white/10" />
        <div className="relative flex items-center gap-3">
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white/20">
            <Icon name="crown" size={28} />
          </span>
          <div className="min-w-0">
            <p className="text-[11px] font-bold uppercase tracking-widest text-white/85">UniSpeak VIP</p>
            <h1 className="text-xl font-bold">VIP Club</h1>
            <p className="mt-0.5 text-xs text-white/85">
              {status === null
                ? "Everything in Premium, plus your own mentor."
                : vip
                  ? `Active until ${fmtDate(status.expires_at)}`
                  : `Everything in Premium, plus your own mentor · ${formatSom(PLAN_PRICES.vip)} / ${PLAN_DAYS} days`}
            </p>
          </div>
        </div>
        {!vip && (
          <button
            type="button"
            onClick={() => navigate(ROUTES.VIP_CHECKOUT)}
            className="relative mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-white py-3 text-sm font-bold text-fuchsia-700 shadow-sm transition-transform active:scale-[0.97]"
          >
            <Icon name="crown" size={16} />
            {status?.plan === "premium" ? "Upgrade to VIP" : "Get VIP"}
          </button>
        )}
      </motion.div>

      <div className="space-y-2.5">
        <Feature
          icon="mic"
          title="Personal AI Mentor"
          text="A dedicated mentor who knows your recent UniSpeak results and coaches your weak spots, session after session."
          locked={!vip}
        >
          <Button size="sm" onClick={() => navigate(mentorPath)}>
            <Icon name="mic" size={14} /> Start a mentor session
          </Button>
        </Feature>
        <Feature
          icon="file-text"
          title="Exclusive materials"
          text="VIP cue cards with band 7+ plans and phrases, and VIP-only sample essays."
          locked={!vip}
        />
        <Feature
          icon="chat"
          title="1-on-1 support"
          text="A direct line to our team for study plans, applications and any question."
          locked={!vip}
        >
          {status?.support_url && (
            <Button size="sm" variant="secondary" onClick={() => telegram.openTelegramLink(status.support_url!)}>
              <Icon name="send" size={14} /> Message your mentor
            </Button>
          )}
        </Feature>
        <Feature
          icon="sparkles"
          title="Early access"
          text={
            vip && status.early_access.length > 0
              ? `In early access now: ${status.early_access.join(", ")}.`
              : "New UniPrism features open to VIP members first. We'll tell you in the bot when one is ready."
          }
          locked={!vip}
        />
      </div>

      {vip && (
        <div className="space-y-4">
          <div>
            <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">VIP cue cards</h2>
            {materials === null ? (
              <Skeleton className="h-16 w-full rounded-2xl" />
            ) : (
              <div className="space-y-2">
                {materials.cue_cards.map((c) => (
                  <CueCardItem key={c.id} card={c} />
                ))}
              </div>
            )}
          </div>
          <div>
            <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-content-faint">VIP sample essays</h2>
            {materials === null ? (
              <Skeleton className="h-16 w-full rounded-2xl" />
            ) : materials.essays.length === 0 ? (
              <p className="rounded-2xl border border-dashed border-border p-5 text-center text-xs text-content-faint">
                VIP essays are on the way. Meanwhile, browse the{" "}
                <Link to={ROUTES.SAMPLE_ESSAYS} className="font-semibold text-accent">
                  sample essay library
                </Link>
                .
              </p>
            ) : (
              <div className="space-y-2">
                {materials.essays.map((e) => (
                  <EssayItem key={e.id} id={e.id} title={e.title} meta={`${e.university} · ${e.word_count} words`} />
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
