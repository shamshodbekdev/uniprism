import { Link } from "react-router-dom";
import { motion } from "framer-motion";

import { Icon } from "@/components/icons";
import { ROUTES } from "@/lib/constants";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-surface-primary px-6 text-center">
      <motion.div
        initial={{ scale: 0.5, opacity: 0, rotate: -10 }}
        animate={{ scale: 1, opacity: 1, rotate: 0 }}
        transition={{ type: "spring", stiffness: 200, damping: 20 }}
        className="flex h-24 w-24 items-center justify-center rounded-3xl bg-accent-soft text-accent"
      >
        <Icon name="info" size={56} strokeWidth={1.25} />
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
      >
        <h1 className="text-4xl font-bold text-content-primary">404</h1>
        <p className="mt-2 text-sm text-content-muted">
          This page is outside the prism.
        </p>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.25 }}
        className="w-full max-w-xs"
      >
        <Link
          to={ROUTES.HOME}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-accent-gradient px-6 py-3 font-semibold text-white shadow-accent transition-all active:scale-95 hover:opacity-90"
        >
          <Icon name="home" size={18} strokeWidth={1.75} />
          Go home
        </Link>
      </motion.div>
    </div>
  );
}
