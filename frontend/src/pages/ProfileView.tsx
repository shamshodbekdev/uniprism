import { useParams } from "react-router-dom";

import { Card } from "@/components/ui/Card";
import { Icon } from "@/components/icons";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { UNIVERSITIES, type StudentProfile } from "@/data/universities";

export default function ProfileView() {
  const { id } = useParams<{ id: string }>();

  let profile: StudentProfile | null = null;
  let uniName = "";

  for (const uni of UNIVERSITIES) {
    const cleanId = (pid: string) => pid.replace("#", "");
    if (cleanId(uni.profiles.green.id) === id) {
      profile = uni.profiles.green;
      uniName = uni.name;
      break;
    }
    if (cleanId(uni.profiles.yellow.id) === id) {
      profile = uni.profiles.yellow;
      uniName = uni.name;
      break;
    }
  }

  if (!profile) {
    return (
      <Card>
        <div className="py-8 text-center">
          <Icon
            name="warning"
            size={40}
            strokeWidth={1.5}
            className="mx-auto text-content-faint"
          />
          <p className="mt-3 text-sm text-content-muted">Profile not found.</p>
        </div>
      </Card>
    );
  }

  const isGreen = profile.tag === "green";

  return (
    <div className="space-y-4">
      {/* Header */}
      <Card>
        <div className="flex items-start gap-3">
          <div
            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl ${
              isGreen
                ? "bg-success-soft text-success"
                : "bg-gold-soft text-gold"
            }`}
          >
            <Icon
              name={isGreen ? "success" : "warning"}
              size={24}
              strokeWidth={1.75}
            />
          </div>
          <div className="flex-1">
            <p className="font-mono text-xs text-content-faint">
              {profile.id}
            </p>
            <h1 className="mt-1 text-base font-bold text-content-primary">
              {uniName}
            </h1>
            <p className="mt-1 text-xs text-content-muted">
              {profile.tag_label}
            </p>
            <div className="mt-2">
              <RatingBadge average={4.9} count={34} />
            </div>
          </div>
        </div>
      </Card>

      {/* Academic */}
      <Card>
        <div className="flex items-center gap-2">
          <Icon name="match" size={16} className="text-accent" />
          <h2 className="text-sm font-bold text-content-primary">
            Academic & Test Scores
          </h2>
        </div>
        <div className="mt-3 space-y-2 text-sm">
          <Row label="Major" value={profile.major} />
          <Row label="Round" value={profile.round} />
          <Row label="Grant" value={profile.financial_aid} />
          <Row label="Demographics" value={profile.demographics} />
        </div>
        <div className="mt-3 space-y-2 border-t border-border pt-3 text-sm">
          <Row label="GPA" value={profile.gpa} />
          <Row label="SAT" value={profile.sat} />
          <Row label="IELTS" value={profile.ielts} />
          {profile.toefl && <Row label="TOEFL" value={profile.toefl} />}
          <Row label="AP/Rigor" value={profile.ap_exams} />
        </div>
      </Card>

      {/* Honors */}
      <Card>
        <div className="flex items-center gap-2">
          <Icon name="star" size={16} className="text-gold" />
          <h2 className="text-sm font-bold text-content-primary">
            Honors & Awards
          </h2>
        </div>
        <ul className="mt-3 space-y-2">
          {profile.honors.map((h, i) => (
            <li key={i} className="flex gap-2 text-sm text-content-muted">
              <Icon
                name="star-filled"
                size={12}
                className="mt-1 shrink-0 text-gold"
              />
              <span>{h}</span>
            </li>
          ))}
        </ul>
      </Card>

      {/* Activities */}
      <Card>
        <div className="flex items-center gap-2">
          <Icon name="activity" size={16} className="text-accent" />
          <h2 className="text-sm font-bold text-content-primary">
            Extracurricular Activities
          </h2>
        </div>
        <ul className="mt-3 space-y-2">
          {profile.activities.map((a, i) => (
            <li key={i} className="flex gap-2 text-sm text-content-muted">
              <Icon
                name="check"
                size={12}
                strokeWidth={2.5}
                className="mt-1 shrink-0 text-accent"
              />
              <span>{a}</span>
            </li>
          ))}
        </ul>
      </Card>

      {/* Essays */}
      <Card>
        <div className="flex items-center gap-2">
          <Icon name="essay" size={16} className="text-accent" />
          <h2 className="text-sm font-bold text-content-primary">
            Essays & LOR
          </h2>
        </div>
        <p className="mt-3 text-sm text-content-muted">
          {profile.essays_and_lor}
        </p>
      </Card>

      {/* Proof of Work */}
      <Card>
        <div className="flex items-center gap-2">
          <Icon name="portfolio" size={16} className="text-success" />
          <h2 className="text-sm font-bold text-content-primary">
            Proof of Work
          </h2>
        </div>
        <ul className="mt-3 space-y-2">
          {profile.proof_of_work.map((p, i) => (
            <li key={i} className="flex gap-2 text-sm text-content-muted">
              <Icon
                name="check"
                size={12}
                strokeWidth={2.5}
                className="mt-1 shrink-0 text-success"
              />
              <span>{p}</span>
            </li>
          ))}
        </ul>
      </Card>

      {/* Source */}
      <Card>
        <p className="flex items-start gap-1 text-xs text-content-faint">
          <Icon name="info" size={12} className="mt-0.5 shrink-0" />
          <span>
            <b className="text-content-muted">Source:</b> {profile.source_type}
          </span>
        </p>
      </Card>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <span className="shrink-0 text-xs uppercase tracking-wider text-content-faint">
        {label}
      </span>
      <span className="text-right text-content-primary">{value}</span>
    </div>
  );
}