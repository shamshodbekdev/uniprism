import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";

import { ROUTES } from "@/lib/constants";
import { Icon, type IconName } from "@/components/icons";

interface NavItem {
  to: string;
  label: string;
  icon: IconName;
}

const NAV_ITEMS: NavItem[] = [
  { to: ROUTES.HOME, label: "Home", icon: "home" },
  { to: ROUTES.ESSAY_AUDIT, label: "Essay", icon: "essay" },
  // UniSpeak is the core feature, so it sits in the middle. Invite moved to
  // Profile and Wallet (both already link to it) to keep the bar at 6 items.
  { to: ROUTES.UNISPEAK, label: "UniSpeak", icon: "mic" },
  // "Grants": "Scholarships" doesn't fit a 6-item bar on small phones.
  { to: ROUTES.SCHOLARSHIPS, label: "Grants", icon: "scholarship" },
  { to: ROUTES.LIVE_CHAT, label: "Study", icon: "users" },
  { to: ROUTES.PROFILE, label: "Profile", icon: "profile" },
];

export function BottomNav() {
  return (
    <nav className="safe-bottom fixed inset-x-0 bottom-0 z-40 border-t border-border bg-surface-primary/90 backdrop-blur-xl">
      <ul className="mx-auto flex max-w-md items-center justify-around px-1 py-2">
        {NAV_ITEMS.map((item) => (
          <li key={item.to} className="flex-1">
            <NavLink
              to={item.to}
              end={item.to === ROUTES.HOME}
              className={({ isActive }) =>
                `relative flex flex-col items-center gap-1 rounded-xl px-1 py-2 transition-colors ${
                  isActive
                    ? "text-accent"
                    : "text-content-muted hover:text-content-primary"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <motion.span
                      layoutId="nav-active"
                      className="absolute inset-0 rounded-xl bg-accent-soft"
                      transition={{
                        type: "spring",
                        stiffness: 400,
                        damping: 30,
                      }}
                    />
                  )}
                  <Icon
                    name={item.icon}
                    size={22}
                    strokeWidth={isActive ? 2.25 : 1.75}
                    className="relative"
                  />
                  <span className="relative text-[10px] font-medium uppercase tracking-wide">
                    {item.label}
                  </span>
                </>
              )}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
