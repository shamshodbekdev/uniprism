import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

import { Card } from "@/components/ui/Card";
import { Icon, type IconName } from "@/components/icons";
import { Avatar } from "@/components/unispeak/Avatar";

import { useUserStore } from "@/store/userStore";
import { ROUTES } from "@/lib/constants";

interface QuickAction {
  label: string;
  icon: IconName;
  to: string;
  badge?: "new" | "hot";
}

const QUICK_ACTIONS: QuickAction[] = [
  { label: "Scholarships", icon: "scholarship", to: ROUTES.SCHOLARSHIPS, badge: "new" },
  { label: "Essay Audit", icon: "essay", to: ROUTES.ESSAY_AUDIT, badge: "hot" },
  { label: "Sample Essays", icon: "star", to: ROUTES.SAMPLE_ESSAYS, badge: "new" },
  { label: "Match Rate", icon: "match", to: ROUTES.MATCH_RATE },
  { label: "Activities", icon: "activity", to: ROUTES.ACTIVITIES, badge: "new" },
  { label: "UniSpeak", icon: "mic", to: ROUTES.UNISPEAK, badge: "new" },
  { label: "Flash Quiz", icon: "quiz", to: ROUTES.QUIZ },
  { label: "Deadlines", icon: "deadline", to: ROUTES.DEADLINES, badge: "new" },
  { label: "Portfolio", icon: "portfolio", to: ROUTES.PORTFOLIO, badge: "hot" },
  { label: "Ask AI", icon: "ai", to: ROUTES.AI_CHAT, badge: "new" },
  { label: "Faculty Connect", icon: "target", to: ROUTES.FACULTY_CONNECT, badge: "new" },
];

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.04 },
  },
};

const item = {
  hidden: { opacity: 0, y: 6 },
  show: { opacity: 1, y: 0 },
};

export default function Home() {
  // FAQAT SHU QATORGA E'TIBOR BERING (EssayAudit bilan bir xil)
  const user = useUserStore((s) => s.user);
  const navigate = useNavigate();

  return (
    <div className="space-y-4">
      {/* Welcome card */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <Card>
          <p className="text-sm text-content-muted">Welcome back,</p>
          <h1 className="mt-1 text-2xl font-bold text-content-primary">
            {user?.full_name ?? "Student"}
          </h1>
          <div className="mt-4 flex items-center gap-6">
            <div>
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Coins
              </p>
              <p className="mt-1 flex items-center gap-1.5 text-xl font-bold text-gold">
                <Icon name="coin" size={20} strokeWidth={1.75} />
                {user?.coin_balance ?? 0}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wider text-content-faint">
                Streak
              </p>
              <p className="mt-1 flex items-center gap-1.5 text-xl font-bold text-content-primary">
                <Icon
                  name="flame"
                  size={20}
                  strokeWidth={1.75}
                  className="text-danger"
                />
                {user?.streak_count ?? 0}
              </p>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* UniSpeak: the core speaking coach */}
      <motion.button
        type="button"
        onClick={() => navigate(ROUTES.UNISPEAK)}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.05 }}
        whileTap={{ scale: 0.98 }}
        className="relative flex w-full items-center gap-3 overflow-hidden rounded-2xl bg-accent-gradient p-4 text-left text-white shadow-accent"
      >
        <span className="absolute -right-6 -top-8 h-24 w-24 rounded-full bg-white/10" />
        <Avatar emotion="happy" size={64} className="shrink-0" />
        <span className="relative min-w-0 flex-1">
          <span className="flex items-center gap-1.5">
            <span className="text-lg font-bold">UniSpeak</span>
            <span className="rounded-full bg-white/25 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider">
              New
            </span>
          </span>
          <span className="mt-0.5 block text-xs leading-snug text-white/85">
            IELTS · CEFR · Daily Talk · Visa · University interviews, scored by AI
          </span>
        </span>
        <Icon name="chevron-right" size={20} className="relative shrink-0" />
      </motion.button>

      {/* Quick actions */}
      <Card>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-content-primary">
            Quick actions
          </h2>
          <span className="text-xs text-content-faint">
            {QUICK_ACTIONS.length} tools
          </span>
        </div>

        <motion.div
          variants={container}
          initial="hidden"
          animate="show"
          className="mt-3 grid grid-cols-2 gap-3"
        >
          {QUICK_ACTIONS.map((action) => (
            <motion.button
              key={action.to}
              variants={item}
              type="button"
              onClick={() => navigate(action.to)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.97 }}
              className="relative flex flex-col items-start gap-2 rounded-xl border border-border bg-surface-subtle p-3 text-left transition-colors hover:border-accent/40 hover:bg-surface-elevated"
            >
              {action.badge && (
                <span
                  className={`absolute right-2 top-2 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white ${
                    action.badge === "hot" ? "bg-accent" : "bg-success"
                  }`}
                >
                  {action.badge}
                </span>
              )}
              <Icon
                name={action.icon}
                size={24}
                strokeWidth={1.75}
                className="text-content-primary"
              />
              <span className="text-xs font-semibold text-content-primary">
                {action.label}
              </span>
            </motion.button>
          ))}
        </motion.div>
      </Card>
    </div>
  );
}
