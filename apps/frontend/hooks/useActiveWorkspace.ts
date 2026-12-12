"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { listWorkspaces } from "@/services/authClient";
import type { WorkspaceInfo } from "@/types/auth";

const ACTIVE_WORKSPACE_KEY = "dbn_active_workspace_id";

export function useActiveWorkspace() {
  const { principal } = useAuth();
  const [selectedId, setSelectedId] = useState<string>("");

  useEffect(() => {
    if (typeof window !== "undefined") {
      const saved = window.localStorage.getItem(ACTIVE_WORKSPACE_KEY);
      if (saved) setSelectedId(saved);
    }
  }, []);

  const query = useQuery<WorkspaceInfo[]>({
    queryKey: ["workspaces", principal?.tenant_id],
    queryFn: listWorkspaces,
    enabled: Boolean(principal),
    staleTime: 20_000,
  });

  const workspaces = query.data ?? [];
  const activeWorkspace = workspaces.find((ws) => ws.id === selectedId) ?? workspaces[0] ?? null;

  const selectWorkspace = (workspaceId: string) => {
    setSelectedId(workspaceId);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(ACTIVE_WORKSPACE_KEY, workspaceId);
    }
  };

  return {
    workspaces,
    activeWorkspace,
    selectWorkspace,
    isLoading: query.isLoading,
    error: query.error instanceof Error ? query.error.message : null,
    refetch: query.refetch,
  };
}
