import { useEffect, useState } from "react";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { scholarshipService, type University, type Portfolio } from "@/services/scholarship";

type Stage = "list" | "detail";

const PAGE_SIZE = 20;

export default function Scholarships() {
  const [stage, setStage] = useState<Stage>("list");
  const [universities, setUniversities] = useState<University[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<University | null>(null);
  const [portfolios, setPortfolios] = useState<Portfolio[]>([]);
  const [portfoliosLoading, setPortfoliosLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    scholarshipService
      .listUniversities({ page, page_size: PAGE_SIZE, search: query || undefined })
      .then((res) => {
        if (cancelled) return;
        setUniversities(res.universities);
        setTotal(res.total);
      })
      .catch((err) => {
        if (cancelled) return;
        console.error(err);
        setError("Could not load universities. Please try again.");
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [page, query]);

  const submitSearch = () => {
    setPage(1);
    setQuery(search.trim());
  };

  const openUniversity = async (uni: University) => {
    setSelected(uni);
    window.scrollTo({ top: 0 });
    setStage("detail");
    setPortfoliosLoading(true);
    try {
      const res = await scholarshipService.listPortfolios(uni.id);
      setPortfolios(res.portfolios);
    } catch (err) {
      console.error(err);
      setPortfolios([]);
    } finally {
      setPortfoliosLoading(false);
    }
  };

  const back = () => {
    setStage("list");
    setSelected(null);
    setPortfolios([]);
  };

  // LIST
  if (stage === "list") {
    return (
      <div className="space-y-4 pb-6">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Icon name="scholarship" size={24} strokeWidth={1.75} />
            </div>
            <div>
              <h1 className="text-base font-semibold text-content-primary">
                Top Universities
              </h1>
              <p className="mt-0.5 text-xs text-content-muted">
                QS World Rankings{total > 0 && ` · ${total} universities`} · Free
              </p>
            </div>
          </div>
        </Card>

        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Search university..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submitSearch()}
            className="flex-1 rounded-xl border border-border bg-surface px-4 py-2 text-sm"
          />
          <Button onClick={submitSearch}>
            <Icon name="search" size={16} />
          </Button>
        </div>

        {loading ? (
          <Card>
            <div className="flex justify-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-accent border-t-transparent" />
            </div>
          </Card>
        ) : error ? (
          <Card>
            <p className="py-6 text-center text-sm text-content-muted">{error}</p>
          </Card>
        ) : universities.length === 0 ? (
          <Card>
            <p className="py-6 text-center text-sm text-content-muted">
              {query ? `No universities match "${query}".` : "No universities yet."}
            </p>
          </Card>
        ) : (
          <div className="space-y-2">
            {universities.map((uni) => (
              <motion.button
                key={uni.id}
                onClick={() => openUniversity(uni)}
                whileTap={{ scale: 0.98 }}
                className="w-full rounded-2xl border border-border bg-surface-elevated p-4 text-left transition-all hover:border-accent/50"
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-bold text-accent">
                    #{uni.qs_rank ?? "—"}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-content-primary">
                      {uni.name}
                    </p>
                    <p className="text-xs text-content-muted">{uni.country}</p>
                  </div>
                  <Icon name="chevron-right" size={16} className="text-content-faint" />
                </div>
              </motion.button>
            ))}
          </div>
        )}

        {total > PAGE_SIZE && (
          <div className="flex justify-center gap-2">
            <Button
              variant="ghost"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              ← Prev
            </Button>
            <span className="self-center text-sm text-content-muted">
              {page} / {Math.ceil(total / PAGE_SIZE)}
            </span>
            <Button
              variant="ghost"
              onClick={() => setPage((p) => p + 1)}
              disabled={page * PAGE_SIZE >= total}
            >
              Next →
            </Button>
          </div>
        )}
      </div>
    );
  }

  // DETAIL
  if (stage === "detail" && selected) {
    const hasDetails = !!selected.famous_for || !!selected.admission_requirements || !!selected.description;

    return (
      <div className="space-y-4 pb-6">
        <Button variant="ghost" onClick={back}>
          ← Back to universities
        </Button>

        {/* Images gallery */}
        {selected.images && selected.images.length > 0 && (
          <div className="grid grid-cols-2 gap-2">
            {selected.images.slice(0, 4).map((img, i) => (
              <div
                key={i}
                className="aspect-video overflow-hidden rounded-xl bg-surface-subtle"
              >
                <img
                  src={`https://commons.wikimedia.org/wiki/Special:FilePath/${encodeURIComponent(img)}?width=800`}
                  alt={`${selected.name} ${i + 1}`}
                  className="h-full w-full object-cover"
                  loading="lazy"
                  onError={(e) => {
                    (e.target as HTMLImageElement).style.display = "none";
                  }}
                />
              </div>
            ))}
          </div>
        )}

        {/* Header */}
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-lg font-bold text-accent">
              #{selected.qs_rank ?? "—"}
            </div>
            <div>
              <h1 className="text-lg font-bold text-content-primary">
                {selected.name}
              </h1>
              <p className="text-sm text-content-muted">
                {selected.city && `${selected.city}, `}
                {selected.country}
                {selected.founded && ` · Founded ${selected.founded}`}
              </p>
              {selected.type && (
                <span className="mt-1 inline-block rounded-full bg-surface-subtle px-2 py-0.5 text-[11px] font-semibold text-content-muted">
                  {selected.type}
                </span>
              )}
            </div>
          </div>
        </Card>

        {/* Key info */}
        <Card>
          <h2 className="mb-3 text-xs font-bold uppercase tracking-wider text-content-muted">
            Key Information
          </h2>
          {!hasDetails ? (
            <p className="py-4 text-center text-sm text-content-muted">
              Detailed information for this university is coming soon.
            </p>
          ) : (
            <div className="space-y-3 text-sm">
              {selected.description && (
                <div>
                  <p className="font-semibold text-content-primary">About</p>
                  <p className="text-content-muted">{selected.description}</p>
                </div>
              )}
              {selected.famous_for && (
                <div>
                  <p className="font-semibold text-content-primary">Famous for</p>
                  <p className="text-content-muted">{selected.famous_for}</p>
                </div>
              )}
              {selected.fields && (
                <div>
                  <p className="font-semibold text-content-primary">Fields</p>
                  <p className="text-content-muted">{selected.fields}</p>
                </div>
              )}
              {selected.admission_requirements && (
                <div>
                  <p className="font-semibold text-content-primary">Admission</p>
                  <p className="whitespace-pre-line text-content-muted">
                    {selected.admission_requirements}
                  </p>
                </div>
              )}
              {selected.language_requirements && (
                <div>
                  <p className="font-semibold text-content-primary">Language</p>
                  <p className="text-content-muted">{selected.language_requirements}</p>
                </div>
              )}
              {selected.tuition && (
                <div>
                  <p className="font-semibold text-content-primary">Tuition</p>
                  <p className="text-content-muted">{selected.tuition}</p>
                </div>
              )}
              {selected.financial_aid && (
                <div>
                  <p className="font-semibold text-content-primary">Financial Aid</p>
                  <p className="text-content-muted">{selected.financial_aid}</p>
                </div>
              )}
              {selected.international_opportunities && (
                <div>
                  <p className="font-semibold text-content-primary">
                    International Opportunities
                  </p>
                  <p className="text-content-muted">
                    {selected.international_opportunities}
                  </p>
                </div>
              )}
              {selected.additional && (
                <div>
                  <p className="font-semibold text-content-primary">Additional</p>
                  <p className="text-content-muted">{selected.additional}</p>
                </div>
              )}
              {selected.website && (
                <div>
                  <a
                    href={selected.website}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-accent underline"
                  >
                    Visit official website →
                  </a>
                </div>
              )}
            </div>
          )}
        </Card>

        {/* Portfolios */}
        <h2 className="text-sm font-bold uppercase tracking-wider text-content-muted">
          Real Portfolios ({portfolios.length})
        </h2>

        {portfoliosLoading ? (
          <Card>
            <div className="flex justify-center py-8">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-accent border-t-transparent" />
            </div>
          </Card>
        ) : portfolios.length === 0 ? (
          <Card>
            <p className="py-6 text-center text-sm text-content-muted">
              No portfolios yet for this university.
            </p>
          </Card>
        ) : (
          <div className="space-y-3">
            {portfolios.map((p) => (
              <Card key={p.id}>
                <div className="flex items-start gap-3">
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-gold-soft text-sm font-bold text-gold">
                    {p.student_name.charAt(0)}
                  </div>
                  <div className="flex-1">
                    <p className="font-semibold text-content-primary">
                      {p.student_name}
                    </p>
                    <p className="text-xs text-content-muted">
                      {p.major} · {p.degree_level}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2 text-xs">
                      {p.gpa && <span className="rounded bg-surface-subtle px-2 py-0.5">GPA {p.gpa}</span>}
                      {p.sat_total && <span className="rounded bg-surface-subtle px-2 py-0.5">SAT {p.sat_total}</span>}
                      {p.ielts && <span className="rounded bg-surface-subtle px-2 py-0.5">IELTS {p.ielts}</span>}
                    </div>
                    {p.scholarship_name && (
                      <p className="mt-2 text-xs font-semibold text-gold">
                        🎓 {p.scholarship_name} — ${p.scholarship_amount?.toLocaleString()}
                      </p>
                    )}
                    {p.essay_excerpt && (
                      <p className="mt-2 text-xs italic text-content-muted">
                        "{p.essay_excerpt}"
                      </p>
                    )}
                    {p.advice && (
                      <p className="mt-2 text-xs text-accent">
                        💡 {p.advice}
                      </p>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    );
  }

  return null;
}
