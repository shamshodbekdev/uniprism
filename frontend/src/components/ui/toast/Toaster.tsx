import { AnimatePresence } from "framer-motion";

import { useToastStore } from "@/store/toastStore";
import { Toast } from "./Toast";

export function Toaster() {
  const { toasts, dismiss } = useToastStore();

  return (
    <div className="pointer-events-none fixed inset-x-0 top-16 z-[100] flex flex-col items-center gap-2 px-4">
      <AnimatePresence initial={false}>
        {toasts.map((toast) => (
          <div key={toast.id} className="w-full max-w-sm">
            <Toast toast={toast} onDismiss={() => dismiss(toast.id)} />
          </div>
        ))}
      </AnimatePresence>
    </div>
  );
}