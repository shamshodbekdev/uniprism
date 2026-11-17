import { type ReactNode } from "react";
import { Navigate } from "react-router-dom";

import { useUserStore } from "@/store/userStore";
import { ROUTES } from "@/lib/constants";

interface ProtectedRouteProps {
  children: ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const isAuthenticated = useUserStore((s) => s.isAuthenticated);

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.HOME} replace />;
  }

  return <>{children}</>;
}
