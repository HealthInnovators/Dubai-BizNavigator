import { z } from "zod";

export const LEAD_INTEREST_CATEGORIES = [
  "Exploring business setup in Dubai",
  "Ready to establish a business",
  "Expanding an existing business",
  "Exploring Mainland versus Free Zone",
  "Looking for licensing guidance",
  "Interested in banking readiness",
  "Interested in ongoing compliance support",
] as const;

export const BUSINESS_TYPE_OPTIONS = [
  "New Venture / Startup",
  "Sole Founder / Consultant",
  "Small or Medium Business (SME)",
  "International Corporate Branch / Subsidiary",
  "Holding / Investment Vehicle",
] as const;

export const PREFERRED_CONTACT_METHODS = [
  "Work Email",
  "Phone / WhatsApp",
  "Scheduled Video Call",
] as const;

export const CONTACT_ENQUIRY_CATEGORIES = [
  "General enquiries",
  "Partnership enquiries",
  "Professional service enquiries",
] as const;

export const LeadQualificationSchema = z.object({
  fullName: z
    .string()
    .trim()
    .min(2, "Please enter your full name (at least 2 characters).")
    .max(120, "Name must be 120 characters or fewer."),
  email: z
    .string()
    .trim()
    .email("Please enter a valid business email address.")
    .max(180, "Email address is too long."),
  interestCategory: z.enum(LEAD_INTEREST_CATEGORIES),
  businessIdea: z
    .string()
    .trim()
    .min(10, "Please share a short description of your business idea (at least 10 characters).")
    .max(1500, "Business description must be 1,500 characters or fewer."),
  // Optional qualification fields so initial submission remains fast and uncluttered
  countryOfResidence: z.string().trim().max(100).optional(),
  nationality: z.string().trim().max(100).optional(),
  phoneCountryCode: z.string().trim().max(10).optional(),
  phoneNumber: z.string().trim().max(30).optional(),
  businessType: z.enum(BUSINESS_TYPE_OPTIONS).optional(),
  industry: z.string().trim().max(120).optional(),
  hasExistingBusiness: z.enum(["yes", "no", "planning"]).optional(),
  preferredContactMethod: z.enum(PREFERRED_CONTACT_METHODS).optional(),
  consentAccepted: z.boolean().refine((val) => val === true, {
    message: "Please confirm you consent to our Privacy Policy before submitting.",
  }),
  // Anti-spam honeypot
  website: z.string().max(200).optional(),
});

export type LeadQualificationInput = z.infer<typeof LeadQualificationSchema>;

export const ContactEnquirySchema = z.object({
  enquiryCategory: z.enum(CONTACT_ENQUIRY_CATEGORIES),
  fullName: z
    .string()
    .trim()
    .min(2, "Please enter your full name (at least 2 characters).")
    .max(120, "Name must be 120 characters or fewer."),
  email: z
    .string()
    .trim()
    .email("Please enter a valid work email address.")
    .max(180, "Email address is too long."),
  organization: z
    .string()
    .trim()
    .max(160, "Organization name must be 160 characters or fewer.")
    .optional(),
  preferredContactMethod: z.enum(PREFERRED_CONTACT_METHODS).optional(),
  phoneCountryCode: z.string().trim().max(10).optional(),
  phoneNumber: z.string().trim().max(30).optional(),
  message: z
    .string()
    .trim()
    .min(10, "Please provide brief details about your enquiry (at least 10 characters).")
    .max(2000, "Message must be 2,000 characters or fewer."),
  consentAccepted: z.boolean().refine((val) => val === true, {
    message: "Please confirm you consent to our Privacy Policy before submitting.",
  }),
  website: z.string().max(200).optional(),
});

export type ContactEnquiryInput = z.infer<typeof ContactEnquirySchema>;
