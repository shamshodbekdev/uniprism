import { motion } from "framer-motion";

import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/icons";
import { telegram } from "@/lib/telegram";

/** Shown after DELETE /users/me succeeds. All local data is already wiped. */
export function AccountDeletedScreen() {
  const inTelegram = telegram.isAvailable();

  return (
    <div className="flex min-h-full flex-col items-center justify-center bg-surface-primary px-6 py-12 text-center">
      <motion.div
        initial={{ scale: 0.6, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: "spring", stiffness: 260, damping: 20 }}
        className="flex h-20 w-20 items-center justify-center rounded-3xl bg-accent-soft text-accent shadow-accent"
      >
        <Icon name="check" size={36} strokeWidth={2.25} />
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
        className="mt-6 max-w-xs"
      >
        <h1 className="text-xl font-bold text-content-primary">Your account has been deleted</h1>
        <p className="mt-2 text-sm leading-relaxed text-content-muted">
          Your profile and all associated data have been permanently removed from UniPrism.
          Thank you for being part of the journey.
        </p>
        <p className="mt-3 text-xs text-content-faint">
          Opening UniPrism again will create a brand-new account.
        </p>
      </motion.div>

      {inTelegram && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="mt-8 w-full max-w-xs"
        >
          <Button fullWidth onClick={() => telegram.close()}>
            Close UniPrism
          </Button>
        </motion.div>
      )}
    </div>
  );
}
