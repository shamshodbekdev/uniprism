import { type ReactNode } from "react";
import { motion } from "framer-motion";
import { useLocation } from "react-router-dom";

import { Header } from "./Header";
import { BottomNav } from "./BottomNav";

interface AppShellProps {
  children: ReactNode;
  title?: string;
  showBack?: boolean;
  showNav?: boolean;
  showSettings?: boolean;
}

export function AppShell({
  children,
  title,
  showBack = false,
  showNav = true,
  showSettings = false,
}: AppShellProps) {
  const location = useLocation();

  return (
    <div className="flex h-[100dvh] w-full flex-col overflow-hidden bg-surface-primary relative">
      <Header title={title} showBack={showBack} showSettings={showSettings} />
      
      <motion.main
        key={location.pathname}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: "easeOut" }}
        // pb-[72px] pastki menyu (BottomNav) balandligiga teng. 
        className={`flex-1 overflow-y-auto px-4 pt-4 ${showNav ? "pb-[72px]" : "pb-4"}`}
      >
        {children}
      </motion.main>
      
      {showNav && <BottomNav />}
    </div>
  );
}