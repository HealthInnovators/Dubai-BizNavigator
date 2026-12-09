"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, CheckCircle2, ChevronDown, Loader2, Send } from "lucide-react";
import { useForm } from "react-hook-form";
import { Alert } from "@/components/ui/alert";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select, Textarea } from "@/components/ui/form-controls";
import { trackConversionEvent } from "@/lib/analytics";
import { getAppRegisterUrl } from "@/lib/config";
import {
  BUSINESS_TYPE_OPTIONS,
  LEAD_INTEREST_CATEGORIES,
  LeadQualificationSchema,
  PREFERRED_CONTACT_METHODS,
  type LeadQualificationInput,
} from "@/lib/lead-schema";
import { cn } from "@/lib/utils";

const COUNTRY_CODES = ["+971", "+44", "+1", "+49", "+33", "+65", "+91", "+61", "Other"];

export function LeadQualificationForm() {
  const [showOptional, setShowOptional] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<{
    referenceId: string;
    deliveryMode: string;
  } | null>(null);
  const formStartedRef = useRef(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<LeadQualificationInput>({
    resolver: zodResolver(LeadQualificationSchema),
    defaultValues: {
      fullName: "",
      email: "",
      interestCategory: "Exploring business setup in Dubai",
      businessIdea: "",
      countryOfResidence: "",
      nationality: "",
      phoneCountryCode: "+971",
      phoneNumber: "",
      businessType: undefined,
      industry: "",
      hasExistingBusiness: undefined,
      preferredContactMethod: "Work Email",
      consentAccepted: false,
      website: "",
    },
  });

  function markFormStart() {
    if (formStartedRef.current) return;
    formStartedRef.current = true;
    trackConversionEvent("lead_form_start", { form: "lead_qualification" });
  }

  async function onSubmit(values: LeadQualificationInput) {
    setServerError(null);
    setConfirmation(null);

    try {
      const response = await fetch("/api/leads", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
      });

      const payload = (await response.json()) as {
        ok?: boolean;
        referenceId?: string;
        deliveryMode?: string;
        error?: string;
      };

      if (!response.ok || !payload.ok) {
        setServerError(
          payload.error || "Unable to submit your details right now. Please try again."
        );
        return;
      }

      trackConversionEvent("lead_form_complete", {
        form: "lead_qualification",
        interestCategory: values.interestCategory,
        businessType: values.businessType,
        preferredContactMethod: values.preferredContactMethod,
        deliveryMode: payload.deliveryMode,
      });

      setConfirmation({
        referenceId: payload.referenceId || "REQ-RECEIVED",
        deliveryMode: payload.deliveryMode || "recorded",
      });
      formStartedRef.current = false;
      reset({
        fullName: "",
        email: "",
        interestCategory: "Exploring business setup in Dubai",
        businessIdea: "",
        countryOfResidence: "",
        nationality: "",
        phoneCountryCode: "+971",
        phoneNumber: "",
        businessType: undefined,
        industry: "",
        hasExistingBusiness: undefined,
        preferredContactMethod: "Work Email",
        consentAccepted: false,
        website: "",
      });
    } catch {
      setServerError(
        "A network error prevented submission. Please verify your connection or email hi@bnav.site."
      );
    }
  }

  return (
    <Card className="shadow-sm">
      <CardHeader>
        <CardTitle className="text-xl">Request Guided Setup &amp; Qualification</CardTitle>
        <CardDescription>
          Share a brief overview to connect with our team. Only four core fields are required; add
          optional context if helpful. Never include passport scans, Emirates IDs, or bank details
          here.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        {confirmation && (
          <Alert variant="success" className="space-y-2.5">
            <div className="flex items-center gap-2 font-semibold">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              <span>Setup request received (Reference: {confirmation.referenceId})</span>
            </div>
            <p className="text-xs text-navy-800">
              {confirmation.deliveryMode === "webhook"
                ? "Your qualification profile has been routed to our onboarding team."
                : "Your qualification profile passed server validation and was saved securely by the local development lead store."}
            </p>
            <div className="pt-1">
              <a
                href={getAppRegisterUrl()}
                className={buttonVariants({ variant: "default", size: "sm" })}
              >
                Or Continue Directly to Self-Serve Registration
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </div>
          </Alert>
        )}

        {serverError && <Alert variant="error">{serverError}</Alert>}

        <form
          onSubmit={handleSubmit(onSubmit)}
          onFocus={markFormStart}
          noValidate
          className="space-y-4"
        >
          <div className="hidden" aria-hidden="true">
            <label htmlFor="lead-hp-website">Leave empty</label>
            <input id="lead-hp-website" tabIndex={-1} autoComplete="off" {...register("website")} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="lead-fullName">Full Name *</Label>
              <Input
                id="lead-fullName"
                placeholder="Amira Al-Rashid"
                aria-invalid={Boolean(errors.fullName)}
                {...register("fullName")}
              />
              {errors.fullName && (
                <p className="text-xs font-medium text-red-700">{errors.fullName.message}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="lead-email">Business Email *</Label>
              <Input
                id="lead-email"
                type="email"
                placeholder="founder@company.com"
                aria-invalid={Boolean(errors.email)}
                {...register("email")}
              />
              {errors.email && (
                <p className="text-xs font-medium text-red-700">{errors.email.message}</p>
              )}
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="lead-interestCategory">Primary Business Interest *</Label>
            <Select id="lead-interestCategory" {...register("interestCategory")}>
              {LEAD_INTEREST_CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="lead-businessIdea">Short Description of Your Business Idea *</Label>
            <Textarea
              id="lead-businessIdea"
              placeholder="Briefly describe your planned products or services, target markets, and expansion timeline..."
              aria-invalid={Boolean(errors.businessIdea)}
              {...register("businessIdea")}
            />
            {errors.businessIdea && (
              <p className="text-xs font-medium text-red-700">{errors.businessIdea.message}</p>
            )}
          </div>

          {/* Progressive Optional Fields */}
          <div className="rounded-xl border border-border bg-secondary/35 p-4">
            <button
              type="button"
              aria-expanded={showOptional}
              onClick={() => setShowOptional((v) => !v)}
              className="flex w-full items-center justify-between text-left text-xs font-semibold text-navy-900"
            >
              <span>Add Optional Qualification Details (Country, Phone, Industry, Contact)</span>
              <ChevronDown
                className={cn(
                  "h-4 w-4 text-muted-foreground transition-transform duration-200",
                  showOptional && "rotate-180 text-gold-700"
                )}
                aria-hidden="true"
              />
            </button>

            {showOptional && (
              <div className="mt-4 space-y-4 border-t border-border pt-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="lead-country">Country of Residence (Optional)</Label>
                    <Input
                      id="lead-country"
                      placeholder="United Kingdom, Singapore, UAE..."
                      {...register("countryOfResidence")}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="lead-nationality">Nationality (Optional)</Label>
                    <Input
                      id="lead-nationality"
                      placeholder="Only needed if assessing visa eligibility"
                      {...register("nationality")}
                    />
                    <p className="text-[11px] text-muted-foreground">
                      Optional — only used when reviewing authority residency rules.
                    </p>
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="lead-phone">Phone with Country Code (Optional)</Label>
                    <div className="flex gap-2">
                      <Select
                        aria-label="Phone country code"
                        className="w-28 shrink-0"
                        {...register("phoneCountryCode")}
                      >
                        {COUNTRY_CODES.map((code) => (
                          <option key={code} value={code}>
                            {code}
                          </option>
                        ))}
                      </Select>
                      <Input
                        id="lead-phone"
                        type="tel"
                        placeholder="50 123 4567"
                        {...register("phoneNumber")}
                      />
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="lead-contactMethod">Preferred Contact Method (Optional)</Label>
                    <Select id="lead-contactMethod" {...register("preferredContactMethod")}>
                      {PREFERRED_CONTACT_METHODS.map((method) => (
                        <option key={method} value={method}>
                          {method}
                        </option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="lead-businessType">Business Type (Optional)</Label>
                    <Select id="lead-businessType" {...register("businessType")}>
                      <option value="">Select type...</option>
                      {BUSINESS_TYPE_OPTIONS.map((type) => (
                        <option key={type} value={type}>
                          {type}
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="lead-industry">Industry (Optional)</Label>
                    <Input
                      id="lead-industry"
                      placeholder="B2B Software, Consulting..."
                      {...register("industry")}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="lead-existing">Existing Business? (Optional)</Label>
                    <Select id="lead-existing" {...register("hasExistingBusiness")}>
                      <option value="">Select...</option>
                      <option value="yes">Yes — expanding an existing business</option>
                      <option value="no">No — starting a new venture</option>
                      <option value="planning">Still evaluating structure</option>
                    </Select>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="space-y-1.5">
            <label className="flex items-start gap-2.5 text-xs leading-relaxed text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                className="mt-0.5 h-4 w-4 rounded border-input accent-navy-900"
                aria-invalid={Boolean(errors.consentAccepted)}
                {...register("consentAccepted")}
              />
              <span>
                I consent to Dubai BizNavigator processing these details to respond to my onboarding
                enquiry, in line with the{" "}
                <Link href="/privacy" className="font-semibold text-gold-700 underline">
                  Privacy Policy
                </Link>{" "}
                and{" "}
                <Link href="/disclaimer" className="font-semibold text-gold-700 underline">
                  Regulatory Disclaimer
                </Link>
                .
              </span>
            </label>
            {errors.consentAccepted && (
              <p className="text-xs font-medium text-red-700">{errors.consentAccepted.message}</p>
            )}
          </div>

          <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:items-center sm:justify-between">
            <Button type="submit" size="lg" disabled={isSubmitting}>
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Submitting...
                </>
              ) : (
                <>
                  <Send className="h-4 w-4" aria-hidden="true" />
                  Submit Qualification Request
                </>
              )}
            </Button>
            <p className="text-xs text-muted-foreground">
              Validated server-side &bull; Protected against spam
            </p>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
