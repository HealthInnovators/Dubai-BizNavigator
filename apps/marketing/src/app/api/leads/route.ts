import { LeadQualificationSchema } from "@/lib/lead-schema";
import { handlePublicSubmission } from "@/lib/leads/handle-submission";

export async function POST(request: Request) {
  return handlePublicSubmission(request, LeadQualificationSchema, "lead_qualification");
}
