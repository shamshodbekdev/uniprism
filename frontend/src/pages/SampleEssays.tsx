import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { AppShell } from "@/components/layout/AppShell";
import { Icon } from "@/components/icons";
import { sampleEssayService } from "@/services/sampleEssayService";
import type { SampleEssayListItem } from "@/types/sampleEssay";

const CATEGORY_LABELS: Record<string, string> = {
  "Academic Passion": "Academic",
  "Books/Literature": "Literature",
  Career: "Career",
  Entrepreneurship: "Startup",
  Challenges: "Challenges",
  "Community Service": "Service",
  Family: "Family",
  "Heritage and Identity": "Identity",
  Humor: "Humor",
  "An Influential Person": "Influence",
  Issues: "Issues",
  Leadership: "Leadership",
  "Personal Growth": "Growth",
  Talent: "Talent",
  Travel: "Travel",
  Vignette: "Vignette",
  "Why Our College": "Why College",
};

const container = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { staggerChildren: 0.06 } },
};

const item = {
  hidden: { opacity: 0, y: 24, scale: 0.98 },
  show: { 
    opacity: 1, 
    y: 0, 
    scale: 1, 
    transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } 
  },
};

export default function SampleEssays() {
  const navigate = useNavigate();
  const [essays, setEssays] = useState<SampleEssayListItem[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    sampleEssayService.categories().then(setCategories).catch(console.error);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    sampleEssayService
      .list({
        category: selectedCategory ?? undefined,
        search: search.trim() || undefined,
        limit: 50,
      })
      .then((data) => {
        if (cancelled) return;
        setEssays(data.items);
        setTotal(data.total);
      })
      .catch(console.error)
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [selectedCategory, search]);

  return (
    <AppShell title="Library" showBack showNav={false}>
      <div className="max-w-3xl mx-auto space-y-8 pb-12">
        {/* Hero Section */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-3 pt-4"
        >
          <div className="inline-flex items-center gap-2 rounded-full bg-accent/10 px-3 py-1 text-xs font-medium text-accent">
            <Icon name="sparkles" size={14} />
            <span>Hand-picked Ivy League Essays</span>
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-content-primary leading-tight">
            Master the Art of<br/>
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent to-accent/60">College Essays</span>
          </h1>
          <p className="text-sm text-content-muted leading-relaxed max-w-md">
            Learn from {total} accepted essays. Each one analyzed to reveal what makes it truly exceptional.
          </p>
        </motion.div>

        {/* Search */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="relative group"
        >
          <div className="absolute inset-0 rounded-2xl bg-accent/20 blur-2xl opacity-0 group-focus-within:opacity-100 transition-opacity duration-500" />
          <div className="relative flex items-center bg-surface-elevated border border-border rounded-2xl px-4 py-3.5 focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20 transition-all duration-300">
            <Icon name="search" size={20} className="text-content-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search essays..."
              className="w-full bg-transparent pl-3 text-sm text-content-primary placeholder:text-content-muted focus:outline-none"
            />
          </div>
        </motion.div>

        {/* Filter Chips */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="flex gap-2 overflow-x-auto pb-2 -mx-4 px-4 scrollbar-hide"
          style={{ scrollbarWidth: "none" }}
        >
          <button
            onClick={() => setSelectedCategory(null)}
            className={`whitespace-nowrap rounded-full px-4 py-2 text-xs font-semibold transition-all duration-300 ${
              selectedCategory === null
                ? "bg-content-primary text-surface-primary shadow-sm"
                : "bg-surface-elevated border border-border text-content-muted hover:text-content-primary"
            }`}
          >
            All
          </button>
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`whitespace-nowrap rounded-full px-4 py-2 text-xs font-semibold transition-all duration-300 ${
                selectedCategory === cat
                  ? "bg-content-primary text-surface-primary shadow-sm"
                  : "bg-surface-elevated border border-border text-content-muted hover:text-content-primary"
              }`}
            >
              {CATEGORY_LABELS[cat] ?? cat}
            </button>
          ))}
        </motion.div>

        {/* List */}
        {loading ? (
          <div className="grid gap-4 py-12">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-36 rounded-[24px] bg-surface-elevated border border-border animate-pulse" />
            ))}
          </div>
        ) : essays.length === 0 ? (
          <div className="py-20 text-center">
            <Icon name="search" size={48} className="mx-auto mb-4 text-content-muted" />
            <p className="text-content-muted">No essays found</p>
          </div>
        ) : (
          <motion.div variants={container} initial="hidden" animate="show" className="grid gap-4">
            {essays.map((essay) => (
              <motion.button
                key={essay.id}
                variants={item}
                onClick={() => navigate(`/sample-essays/${essay.id}`)}
                className="group relative w-full text-left"
              >
                <div className="absolute -inset-[1px] rounded-[24px] bg-gradient-to-b from-accent/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-sm" />
                <div className="relative overflow-hidden rounded-[24px] border border-border bg-surface-elevated p-5 transition-all duration-500 group-hover:border-accent/50 group-hover:shadow-md">
                  <div className="flex items-start justify-between gap-4 mb-3">
                    <div className="flex-1 min-w-0">
                      <h3 className="text-lg font-semibold text-content-primary leading-snug tracking-tight line-clamp-2 group-hover:text-accent transition-colors duration-300">
                        {essay.title}
                      </h3>
                      
                      <div className="mt-2 flex items-center gap-2">
                        <img
                          src={essay.avatar_url || "/authors/anonymous-student.jpg"}
                          alt={essay.author_name}
                          className="h-6 w-6 rounded-full object-cover border border-border"
                        />
                        <p className="text-xs font-medium text-content-muted truncate">
                          {essay.author_name}
                        </p>
                      </div>
                    </div>
                    <span className="rounded-full bg-surface-primary border border-border px-2.5 py-1 text-[10px] font-bold text-content-muted tracking-wider uppercase">
                      {essay.word_count}w
                    </span>
                  </div>

                  <div className="flex items-center gap-3 text-[11px] text-content-muted mt-4">
                    <span className="inline-flex items-center gap-1.5">
                      <Icon name="scholarship" size={12} />
                      {essay.university.replace(" University", "")}
                    </span>
                    <span className="w-1 h-1 rounded-full bg-border" />
                    <span className="font-medium text-content-primary">
                      {CATEGORY_LABELS[essay.category] ?? essay.category}
                    </span>
                    <span className="w-1 h-1 rounded-full bg-border" />
                    <span>{essay.view_count} views</span>
                  </div>
                </div>
              </motion.button>
            ))}
          </motion.div>
        )}
      </div>
    </AppShell>
  );
}