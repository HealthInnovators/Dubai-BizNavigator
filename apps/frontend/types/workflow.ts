import { z } from "zod";

export const JobStatusSchema = z.enum([
  "queued",
  "running",
  "awaiting_hitl",
  "completed",
  "failed",
  "cancelled",
]);

export type JobStatus = z.infer<typeof JobStatusSchema>;

export const HealthResponseSchema = z.object({
  status: z.string(),
  app: z.string(),
  version: z.string(),
  environment: z.string(),
  timestamp: z.string(),
});

export type HealthResponse = z.infer<typeof HealthResponseSchema>;

export const WorkflowJobResponseSchema = z.object({
  job_id: z.string(),
  tenant_id: z.string(),
  session_id: z.string(),
  workflow_type: z.string(),
  status: JobStatusSchema,
  trace_id: z.string().nullable().optional(),
  created_at: z.string(),
  updated_at: z.string(),
  message: z.string(),
});

export type WorkflowJobResponse = z.infer<typeof WorkflowJobResponseSchema>;

export const StreamEventSchema = z.object({
  event_id: z.string(),
  event_type: z.string(),
  job_id: z.string(),
  status: JobStatusSchema,
  message: z.string(),
  timestamp: z.string(),
  data: z.record(z.unknown()).default({}),
});

export type StreamEvent = z.infer<typeof StreamEventSchema>;
