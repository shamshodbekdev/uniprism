import { motion } from "framer-motion";

import { Icon } from "@/components/icons";

interface LoadingScreenProps {
  message?: string;
}

export function LoadingScreen({ message = "Loading..." }: LoadingScreenProps) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-surface-primary px-6">
      <motion.div
        animate={{ rotate: 360 }}
        transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
        className="relative h-16 w-16"
      >
        <div className="absolute inset-0 rounded-full border-2 border-accent/30" />
        <div className="absolute inset-0 rounded-full border-t-2 border-accent" />
      </motion.div>

      <div className="flex flex-col items-center gap-2">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
          <Icon name="sparkles" size={20} strokeWidth={1.75} />
        </div>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="text-sm text-content-muted"
        >
          {message}
        </motion.p>
      </div>
    </div>
  );
}
