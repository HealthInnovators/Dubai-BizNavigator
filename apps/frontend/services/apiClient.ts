import { frontendEnv } from "@/lib/env";
import { authenticatedFetch } from "@/services/authClient";
import {
  HealthResponseSchema,
  WorkflowJobResponseSchema,
  type HealthResponse,
  type WorkflowJobResponse,
} from "@/types/workflow";

export async function fetchBackendHealth(): Promise<HealthResponse> {
  const response = await fetch(`${frontendEnv.apiBaseUrl}/api/v1/health`, {
    method: "GET",
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return HealthResponseSchema.parse(await response.json());
}

export async function enqueueWorkflowJob(
  sessionId: string,
  workspaceId: string
): Promise<WorkflowJobResponse> {
  const response = await authenticatedFetch("/api/v1/workflows/jobs", {
    method: "POST",
    body: JSON.stringify({
      session_id: sessionId,
      workflow_type: "foundation_diagnostic",
      input_payload: { workspace_id: workspaceId },
    }),
  });
  if (!response.ok) {
    throw new Error(`Failed to enqueue workflow job (${response.status}). Sign in required.`);
  }
  return WorkflowJobResponseSchema.parse(await response.json());
}
