import { motion } from "framer-motion";

import { Icon, type IconName } from "@/components/icons";

interface OnboardingSlideProps {
  icon: IconName;
  title: string;
  description: string;
  gradient: string;
}

export function OnboardingSlide({
  icon,
  title,
  description,
  gradient,
}: OnboardingSlideProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center px-6 text-center">
      <motion.div
        initial={{ scale: 0.5, opacity: 0, rotate: -10 }}
        animate={{ scale: 1, opacity: 1, rotate: 0 }}
        transition={{ type: "spring", stiffness: 200, damping: 20 }}
        className={`flex h-32 w-32 items-center justify-center rounded-3xl ${gradient}`}
      >
        <Icon name={icon} size={64} strokeWidth={1.25} />
      </motion.div>

      <motion.h2
        initial={{ y: 20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.15 }}
        className="mt-8 text-2xl font-bold text-content-primary"
      >
        {title}
      </motion.h2>

      <motion.p
        initial={{ y: 20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.25 }}
        className="mt-3 max-w-sm text-sm text-content-muted"
      >
        {description}
      </motion.p>
    </div>
  );
}