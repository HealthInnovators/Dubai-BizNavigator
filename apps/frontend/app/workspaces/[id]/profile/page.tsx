"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { BusinessIntakeWizard } from "@/components/intake/BusinessIntakeWizard";
import { Button } from "@/components/ui/button";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";

export default function WorkspaceProfileEditorPage() {
  const params = useParams<{ id: string }>();
  const workspaceId = params?.id ?? "";
  const { workspaces } = useActiveWorkspace();
  const matched = workspaces.find((ws) => ws.id === workspaceId);

  return (
    <DashboardShell
      title="Business Profile Editor"
      description="Resume and update your 18-field business profile before running licensing scoring or registration prep."
      actions={
        <Link href="/workspaces">
          <Button variant="outline" size="sm" className="gap-1.5">
            <ArrowLeft className="h-4 w-4" />
            All Workspaces
          </Button>
        </Link>
      }
    >
      <BusinessIntakeWizard workspaceId={workspaceId} initialWorkspaceName={matched?.name || ""} />
    </DashboardShell>
  );
}
