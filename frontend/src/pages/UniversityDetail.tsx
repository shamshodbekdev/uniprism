import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon } from "@/components/icons";
import { UNIVERSITIES } from "@/data/universities";

export default function UniversityDetail() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();

  const university = UNIVERSITIES.find((u) => u.slug === slug);

  if (!university) {
    return (
      <Card>
        <div className="py-8 text-center">
          <Icon
            name="warning"
            size={40}
            strokeWidth={1.5}
            className="mx-auto text-content-faint"
          />
          <p className="mt-3 text-sm text-content-muted">
            University not found.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <Card>
        <div className="flex items-center gap-3">
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-xl font-bold text-accent">
            {university.qs_rank}
          </div>
          <div className="flex-1">
            <h1 className="text-base font-bold text-content-primary">
              {university.name}
            </h1>
            <p className="mt-0.5 text-xs text-content-muted">
              {university.flag} {university.country} · QS #{university.qs_rank}
            </p>
          </div>
        </div>
      </Card>

      {/* Green Profile */}
      <motion.button
        type="button"
        onClick={() =>
          navigate(
            `/portfolio/profile/${university.profiles.green.id.replace("#", "")}`,
          )
        }
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full rounded-2xl border-2 border-success/30 bg-success-soft/40 p-4 text-left transition-all hover:border-success/60 active:scale-[0.99]"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-success/20 text-success">
              <Icon name="success" size={20} strokeWidth={1.75} />
            </div>
            <div>
              <p className="text-sm font-bold text-content-primary">
                Green Profile
              </p>
              <p className="text-xs text-content-muted">
                {university.profiles.green.tag_label}
              </p>
            </div>
          </div>
          <Icon
            name="chevron-right"
            size={18}
            strokeWidth={2}
            className="text-content-faint"
          />
        </div>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          <span className="flex items-center gap-1 rounded-full bg-surface-elevated px-2 py-1 text-content-muted">
            <Icon name="match" size={10} />
            SAT {university.profiles.green.sat.split(" ")[0]}
          </span>
          <span className="flex items-center gap-1 rounded-full bg-surface-elevated px-2 py-1 text-content-muted">
            <Icon name="essay" size={10} />
            {university.profiles.green.major.split(" in ")[1]?.slice(0, 22) ||
              university.profiles.green.major.slice(0, 22)}
            ...
          </span>
        </div>
      </motion.button>

      {/* Yellow Profile */}
      <motion.button
        type="button"
        onClick={() =>
          navigate(
            `/portfolio/profile/${university.profiles.yellow.id.replace("#", "")}`,
          )
        }
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.05 }}
        className="w-full rounded-2xl border-2 border-gold/30 bg-gold-soft/40 p-4 text-left transition-all hover:border-gold/60 active:scale-[0.99]"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-gold/20 text-gold">
              <Icon name="warning" size={20} strokeWidth={1.75} />
            </div>
            <div>
              <p className="text-sm font-bold text-content-primary">
                Yellow Profile
              </p>
              <p className="text-xs text-content-muted">
                {university.profiles.yellow.tag_label}
              </p>
            </div>
          </div>
          <Icon
            name="chevron-right"
            size={18}
            strokeWidth={2}
            className="text-content-faint"
          />
        </div>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          <span className="flex items-center gap-1 rounded-full bg-surface-elevated px-2 py-1 text-content-muted">
            <Icon name="match" size={10} />
            SAT {university.profiles.yellow.sat.split(" ")[0]}
          </span>
          <span className="flex items-center gap-1 rounded-full bg-surface-elevated px-2 py-1 text-content-muted">
            <Icon name="essay" size={10} />
            {university.profiles.yellow.major.split(" in ")[1]?.slice(0, 22) ||
              university.profiles.yellow.major.slice(0, 22)}
            ...
          </span>
        </div>
      </motion.button>
    </div>
  );
}