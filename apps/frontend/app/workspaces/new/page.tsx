"use client";

import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { BusinessIntakeWizard } from "@/components/intake/BusinessIntakeWizard";
import { Button } from "@/components/ui/button";

export default function NewWorkspaceWizardPage() {
  const router = useRouter();

  return (
    <DashboardShell
      title="Create New Business Profile"
      description="9-step guided Dubai setup intake. Save anytime and resume across sessions."
      actions={
        <Link href="/workspaces">
          <Button variant="outline" size="sm" className="gap-1.5">
            <ArrowLeft className="h-4 w-4" />
            All Workspaces
          </Button>
        </Link>
      }
    >
      <BusinessIntakeWizard
        onWorkspaceCreated={(workspaceId) => {
          router.replace(`/workspaces/${workspaceId}/profile`);
        }}
      />
    </DashboardShell>
  );
}
