import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { AppShell } from "@/components/layout/AppShell";
import { Icon } from "@/components/icons";
import { sampleEssayService } from "@/services/sampleEssayService";
import type { SampleEssayDetail as SampleEssayDetailType } from "@/types/sampleEssay";

export default function SampleEssayDetail() {
  const { id } = useParams<{ id: string }>();
  const [essay, setEssay] = useState<SampleEssayDetailType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    sampleEssayService
      .getById(Number(id))
      .then(setEssay)
      .catch((err) => setError(err.message ?? "Failed to load"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <AppShell title="" showBack showNav={false}>
        <div className="max-w-2xl mx-auto space-y-6 py-8">
          <div className="h-8 w-1/3 animate-pulse rounded-xl bg-surface-elevated border border-border" />
          <div className="h-4 w-1/2 animate-pulse rounded-xl bg-surface-elevated border border-border" />
          <div className="mt-10 space-y-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div
                key={i}
                className="h-4 animate-pulse rounded-xl bg-surface-elevated border border-border"
                style={{ width: `${Math.random() * 40 + 60}%` }}
              />
            ))}
          </div>
        </div>
      </AppShell>
    );
  }

  if (error || !essay) {
    return (
      <AppShell title="" showBack showNav={false}>
        <div className="py-20 text-center">
          <p className="text-content-muted">{error ?? "Essay not found"}</p>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell title="" showBack showNav={false}>
      <div className="max-w-2xl mx-auto pb-16">
        {/* Header */}
        <motion.header
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="pt-6 mb-8 space-y-5"
        >
          <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold tracking-wider uppercase">
            <span className="rounded-full bg-accent/10 text-accent px-2.5 py-1">
              {essay.category}
            </span>
            <span className="rounded-full bg-surface-elevated border border-border text-content-muted px-2.5 py-1">
              {essay.word_count} words
            </span>
            <span className="rounded-full bg-surface-elevated border border-border text-content-muted px-2.5 py-1">
              {essay.view_count} views
            </span>
          </div>

          <h1 className="text-3xl md:text-4xl font-bold leading-[1.15] tracking-tight text-content-primary">
            {essay.title}
          </h1>

          <div className="flex items-center gap-4 pt-2">
            <img
              src={essay.avatar_url || "/authors/anonymous-student.jpg"}
              alt={essay.author_name}
              className="h-12 w-12 shrink-0 rounded-full object-cover border border-border shadow-sm"
            />
            <div>
              <p className="text-sm font-semibold text-content-primary">
                {essay.author_name}
              </p>
              <p className="text-xs text-content-muted">{essay.university}</p>
            </div>
          </div>
        </motion.header>

        {/* The Essay Content - Book-like */}
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="relative mb-12"
        >
          <div className="absolute -left-4 top-0 bottom-0 w-1 bg-gradient-to-b from-accent/40 via-accent/10 to-transparent rounded-full hidden md:block" />

          <div className="md:pl-6">
            <div className="mb-6 flex items-center gap-2">
              <Icon name="essay" size={16} className="text-accent" />
              <h2 className="text-[11px] font-bold uppercase tracking-[0.15em] text-content-muted">
                The Essay
              </h2>
              <div className="h-px flex-1 bg-border ml-2" />
            </div>

            <div className="prose prose-lg max-w-none whitespace-pre-wrap font-serif text-[17px] md:text-[18px] leading-[1.85] text-content-primary selection:bg-accent/20">
              {essay.content}
            </div>
          </div>
        </motion.section>

        {/* Analysis */}
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="mb-8"
        >
          <div className="rounded-[24px] border border-border bg-surface-elevated p-6 md:p-8 shadow-sm">
            <div className="mb-5 flex items-center gap-2">
              <Icon name="sparkles" size={18} className="text-accent" />
              <h2 className="text-[11px] font-bold uppercase tracking-[0.15em] text-content-muted">
                Why It Worked
              </h2>
            </div>
            <p className="whitespace-pre-wrap text-[15px] leading-[1.7] text-content-primary">
              {essay.analysis}
            </p>
          </div>
        </motion.section>

        {/* Strengths */}
        {essay.ai_strengths.length > 0 && (
          <motion.section
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="mb-10"
          >
            <div className="mb-5 flex items-center gap-2">
              <Icon name="check" size={18} className="text-accent" />
              <h2 className="text-[11px] font-bold uppercase tracking-[0.15em] text-content-muted">
                Key Strengths
              </h2>
            </div>
            <div className="grid gap-3">
              {essay.ai_strengths.map((strength, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 + idx * 0.05 }}
                  className="group flex items-center gap-4 rounded-2xl border border-border bg-surface-elevated p-4 transition-colors hover:border-accent/30 shadow-sm"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent/10 text-accent">
                    <Icon name="check" size={14} strokeWidth={3} />
                  </div>
                  <span className="text-sm font-medium text-content-primary">
                    {strength}
                  </span>
                </motion.div>
              ))}
            </div>
          </motion.section>
        )}

        {/* Tags */}
        {essay.tags.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
            className="flex flex-wrap gap-2 pt-6 border-t border-border"
          >
            {essay.tags.map((tag) => (
              <span
                key={tag}
                className="rounded-full bg-surface-elevated border border-border px-3 py-1.5 text-[11px] font-medium text-content-muted hover:text-content-primary transition-colors cursor-default"
              >
                #{tag}
              </span>
            ))}
          </motion.div>
        )}
      </div>
    </AppShell>
  );
}