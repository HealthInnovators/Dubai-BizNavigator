"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import {
  fetchCurrentPrincipal,
  getStoredTokens,
  logoutSession,
} from "@/services/authClient";
import type { AuthenticatedPrincipal } from "@/types/auth";

interface AuthContextValue {
  principal: AuthenticatedPrincipal | null;
  isLoading: boolean;
  refreshPrincipal: () => Promise<AuthenticatedPrincipal | null>;
  logout: () => Promise<void>;
  switchOrg: (organizationId: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [principal, setPrincipal] = useState<AuthenticatedPrincipal | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshPrincipal = useCallback(async () => {
    const tokens = getStoredTokens();
    if (!tokens?.accessToken) {
      setPrincipal(null);
      setIsLoading(false);
      return null;
    }
    try {
      const me = await fetchCurrentPrincipal();
      setPrincipal(me);
      return me;
    } catch {
      setPrincipal(null);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshPrincipal();
  }, [refreshPrincipal]);

  const logout = useCallback(async () => {
    await logoutSession();
    setPrincipal(null);
    window.location.assign("/login");
  }, []);

  const switchOrg = useCallback(
    async (organizationId: string) => {
      window.location.assign("/login?organization_id=" + encodeURIComponent(organizationId));
    },
    [refreshPrincipal]
  );

  return (
    <AuthContext.Provider value={{ principal, isLoading, refreshPrincipal, logout, switchOrg }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}
