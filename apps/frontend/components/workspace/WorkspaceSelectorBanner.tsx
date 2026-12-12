"use client";

import Link from "next/link";
import { Building2, Plus } from "lucide-react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import type { WorkspaceInfo } from "@/types/auth";

interface WorkspaceSelectorBannerProps {
  workspaces: WorkspaceInfo[];
  activeWorkspace: WorkspaceInfo | null;
  onSelect: (id: string) => void;
  isLoading: boolean;
  error: string | null;
}

export function WorkspaceSelectorBanner({
  workspaces,
  activeWorkspace,
  onSelect,
  isLoading,
  error,
}: WorkspaceSelectorBannerProps) {
  if (error) {
    return <Alert variant="destructive">Unable to load organization workspaces: {error}</Alert>;
  }

  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-between py-4 text-sm text-muted-foreground">
          <span>Loading active business workspace...</span>
        </CardContent>
      </Card>
    );
  }

  if (workspaces.length === 0) {
    return (
      <Card className="border-primary/30 bg-primary/5">
        <CardContent className="flex flex-col gap-3 py-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-semibold">No Business Workspace Found</p>
            <p className="text-xs text-muted-foreground">
              Create your first Dubai business workspace to unlock licensing analysis, registration
              dossiers, and compliance workflows.
            </p>
          </div>
          <Link href="/workspaces/new">
            <Button size="sm" className="gap-1.5">
              <Plus className="h-4 w-4" />
              Create Business Profile
            </Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-primary/15 text-primary">
            <Building2 className="h-4 w-4" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Active Workspace
              </span>
              {activeWorkspace?.current_gate_state ? (
                <Badge variant="outline">{activeWorkspace.current_gate_state}</Badge>
              ) : null}
              <Badge variant="secondary">{activeWorkspace?.status ?? "draft"}</Badge>
            </div>
            <p className="text-sm font-semibold">{activeWorkspace?.name}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Select
            aria-label="Select business workspace"
            className="w-56"
            value={activeWorkspace?.id ?? ""}
            onChange={(e) => onSelect(e.target.value)}
          >
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name}
              </option>
            ))}
          </Select>
          <Link href="/workspaces/new">
            <Button size="sm" variant="outline" className="gap-1.5">
              <Plus className="h-4 w-4" />
              New Workspace
            </Button>
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
