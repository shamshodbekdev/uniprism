import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon } from "@/components/icons";
import { UNIVERSITIES } from "@/data/universities";

const RANK_FILTERS = [
  { id: "all", label: "All" },
  { id: "top10", label: "Top 10" },
  { id: "top50", label: "Top 50" },
  { id: "top100", label: "Top 100" },
  { id: "top500", label: "Top 500" },
];

const COUNTRY_FILTERS = [
  { id: "all", label: "All" },
  { id: "USA", label: "USA" },
  { id: "UK", label: "UK" },
  { id: "Europe", label: "Europe" },
  { id: "Asia", label: "Asia" },
];

export default function Portfolio() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [rankFilter, setRankFilter] = useState("all");
  const [countryFilter, setCountryFilter] = useState("all");

  const filtered = useMemo(() => {
    return UNIVERSITIES.filter((uni) => {
      if (
        search &&
        !uni.name.toLowerCase().includes(search.toLowerCase()) &&
        !uni.country.toLowerCase().includes(search.toLowerCase())
      ) {
        return false;
      }
      if (rankFilter !== "all") {
        const max = parseInt(rankFilter.replace("top", ""), 10);
        if (uni.qs_rank > max) return false;
      }
      if (countryFilter !== "all") {
        if (countryFilter === "Europe") {
          if (
            !["UK", "Switzerland", "Germany", "Netherlands"].includes(
              uni.country,
            )
          )
            return false;
        } else if (countryFilter === "Asia") {
          if (
            !["Singapore", "China", "Japan", "South Korea"].includes(uni.country)
          )
            return false;
        } else if (uni.country !== countryFilter) {
          return false;
        }
      }
      return true;
    });
  }, [search, rankFilter, countryFilter]);

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex items-start gap-3">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-accent">
            <Icon name="portfolio" size={26} strokeWidth={1.75} />
          </div>
          <div className="flex-1">
            <h1 className="text-lg font-bold text-content-primary">
              Top University Portfolios
            </h1>
            <p className="mt-1 text-xs text-content-muted">
              Real profiles from students admitted to the world's top 1000
              universities.
            </p>
          </div>
        </div>

        <div className="relative mt-3">
          <Icon
            name="search"
            size={16}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-content-faint"
          />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by university name or country..."
            className="input-base pl-9"
          />
        </div>
      </Card>

      <Card>
        <p className="text-xs uppercase tracking-wider text-content-faint">
          QS Rank
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          {RANK_FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setRankFilter(f.id)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                rankFilter === f.id
                  ? "border-accent bg-accent-soft text-content-primary"
                  : "border-border bg-surface-subtle text-content-muted hover:text-content-primary"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        <p className="mt-3 text-xs uppercase tracking-wider text-content-faint">
          Country
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          {COUNTRY_FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setCountryFilter(f.id)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                countryFilter === f.id
                  ? "border-accent bg-accent-soft text-content-primary"
                  : "border-border bg-surface-subtle text-content-muted hover:text-content-primary"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </Card>

      <div className="flex items-center justify-between px-1">
        <p className="text-xs text-content-muted">
          <b className="text-content-primary">{filtered.length}</b>{" "}
          {filtered.length === 1 ? "university" : "universities"}
        </p>
        {(search || rankFilter !== "all" || countryFilter !== "all") && (
          <button
            type="button"
            onClick={() => {
              setSearch("");
              setRankFilter("all");
              setCountryFilter("all");
            }}
            className="flex items-center gap-1 text-xs text-accent hover:underline"
          >
            <Icon name="close" size={12} strokeWidth={2.5} />
            Clear filters
          </button>
        )}
      </div>

      {filtered.length === 0 ? (
        <Card>
          <div className="py-8 text-center">
            <Icon
              name="search"
              size={40}
              strokeWidth={1.5}
              className="mx-auto text-content-faint"
            />
            <p className="mt-3 text-sm text-content-muted">
              No universities match your filters.
            </p>
          </div>
        </Card>
      ) : (
        <div className="space-y-3">
          {filtered.map((uni, i) => (
            <motion.button
              key={uni.slug}
              type="button"
              onClick={() => navigate(`/portfolio/${uni.slug}`)}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.03, duration: 0.2 }}
              className="flex w-full items-center gap-3 rounded-2xl border border-border bg-surface-elevated p-4 text-left transition-colors hover:border-accent/40 hover:bg-surface-subtle active:scale-[0.99]"
            >
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-xl font-bold text-accent">
                {uni.qs_rank}
              </div>
              <div className="flex-1 min-w-0">
                <p className="truncate text-sm font-semibold text-content-primary">
                  {uni.name}
                </p>
                <p className="mt-0.5 text-xs text-content-muted">
                  {uni.flag} {uni.country} · QS #{uni.qs_rank}
                </p>
                <p className="mt-1 text-[11px] text-content-faint">
                  2 sample profiles
                </p>
              </div>
              <Icon
                name="chevron-right"
                size={18}
                strokeWidth={2}
                className="text-content-faint"
              />
            </motion.button>
          ))}
        </div>
      )}

      <p className="pb-2 text-center text-xs text-content-faint">
        Showing {filtered.length} of {UNIVERSITIES.length} universities
      </p>
    </div>
  );
}