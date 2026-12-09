import { ContactEnquirySchema } from "@/lib/lead-schema";
import { handlePublicSubmission } from "@/lib/leads/handle-submission";

export async function POST(request: Request) {
  return handlePublicSubmission(request, ContactEnquirySchema, "contact_enquiry");
}
