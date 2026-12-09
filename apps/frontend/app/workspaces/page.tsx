"use client";

import Link from "next/link";
import { Building2, Edit3, FileCheck2, Landmark, Plus, Scale, ShieldCheck } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";

export default function WorkspacesPage() {
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  return (
    <DashboardShell
      title="Business Workspaces"
      description="Create, switch, and manage isolated Dubai setup workspaces for entities and founders."
      actions={
        <Link href="/workspaces/new">
          <Button className="gap-1.5">
            <Plus className="h-4 w-4" />
            New Business Profile
          </Button>
        </Link>
      }
    >
      <div className="space-y-6">
        {error ? <Alert variant="destructive">{error}</Alert> : null}

        {isLoading ? (
          <Card>
            <CardContent className="py-8 text-center text-sm text-muted-foreground">
              Loading organization workspaces...
            </CardContent>
          </Card>
        ) : workspaces.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle>No Workspaces Created Yet</CardTitle>
              <CardDescription>
                Start the 9-step founder onboarding wizard to create your first Dubai entity
                workspace.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Link href="/workspaces/new">
                <Button className="gap-1.5">
                  <Plus className="h-4 w-4" />
                  Launch 9-Step Business Wizard
                </Button>
              </Link>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {workspaces.map((ws) => {
              const isSelected = ws.id === activeWorkspace?.id;
              return (
                <Card
                  key={ws.id}
                  className={isSelected ? "border-primary/60 bg-primary/5" : "border-border"}
                >
                  <CardHeader>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-9 w-9 items-center justify-center rounded-md bg-primary/15 text-primary">
                          <Building2 className="h-4 w-4" />
                        </div>
                        <div>
                          <CardTitle className="text-base">{ws.name}</CardTitle>
                          <CardDescription>Gate: {ws.current_gate_state}</CardDescription>
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {isSelected ? <Badge>Active</Badge> : null}
                        <Badge variant="outline">{ws.status}</Badge>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                      <div>
                        Gate State:{" "}
                        <span className="font-semibold text-foreground">
                          {ws.current_gate_state}
                        </span>
                      </div>
                      <div>Created: {new Date(ws.created_at).toLocaleDateString()}</div>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      {!isSelected ? (
                        <Button size="sm" variant="outline" onClick={() => selectWorkspace(ws.id)}>
                          Set Active
                        </Button>
                      ) : null}
                      <Link href={`/workspaces/${ws.id}/profile`}>
                        <Button size="sm" variant="outline" className="gap-1">
                          <Edit3 className="h-3.5 w-3.5" />
                          Edit Profile
                        </Button>
                      </Link>
                      <Link href="/licensing" onClick={() => selectWorkspace(ws.id)}>
                        <Button size="sm" variant="outline" className="gap-1">
                          <Scale className="h-3.5 w-3.5" />
                          Licensing
                        </Button>
                      </Link>
                      <Link href="/registration" onClick={() => selectWorkspace(ws.id)}>
                        <Button size="sm" variant="outline" className="gap-1">
                          <FileCheck2 className="h-3.5 w-3.5" />
                          Registration
                        </Button>
                      </Link>
                      <Link href="/banking" onClick={() => selectWorkspace(ws.id)}>
                        <Button size="sm" variant="outline" className="gap-1">
                          <Landmark className="h-3.5 w-3.5" />
                          Banking
                        </Button>
                      </Link>
                      <Link href="/compliance" onClick={() => selectWorkspace(ws.id)}>
                        <Button size="sm" variant="outline" className="gap-1">
                          <ShieldCheck className="h-3.5 w-3.5" />
                          Compliance
                        </Button>
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </DashboardShell>
  );
}
