"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Briefcase,
  CheckCircle2,
  Handshake,
  Loader2,
  Mail,
  MessageSquare,
  Send,
  ShieldCheck,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select, Textarea } from "@/components/ui/form-controls";
import { trackConversionEvent } from "@/lib/analytics";
import { SITE_CONFIG } from "@/lib/config";
import {
  CONTACT_ENQUIRY_CATEGORIES,
  ContactEnquirySchema,
  PREFERRED_CONTACT_METHODS,
  type ContactEnquiryInput,
} from "@/lib/lead-schema";
import { cn } from "@/lib/utils";

const ENQUIRY_CHANNELS: {
  id: ContactEnquiryInput["enquiryCategory"];
  title: string;
  description: string;
  formTitle: string;
  formDescription: string;
}[] = [
  {
    id: "General enquiries",
    title: "General enquiries",
    description:
      "Questions about how Dubai BizNavigator works, platform capabilities, workspace access, or documentation.",
    formTitle: "General Enquiry",
    formDescription: "Ask a general question about the platform or share feedback with our team.",
  },
  {
    id: "Partnership enquiries",
    title: "Partnership enquiries",
    description:
      "Collaborations with Free Zone ecosystems, startup accelerators, institutional partners, or channel programs.",
    formTitle: "Partnership Enquiry",
    formDescription:
      "Tell us about your organization and the partnership structure you are exploring.",
  },
  {
    id: "Professional service enquiries",
    title: "Professional service enquiries",
    description:
      "Inquiries from corporate service providers, legal counsel, tax advisors, or multi-client advisory practices.",
    formTitle: "Professional Service Enquiry",
    formDescription:
      "Share how your advisory practice supports Dubai company formation or client compliance.",
  },
];

const COUNTRY_CODES = ["+971", "+44", "+1", "+49", "+33", "+65", "+91", "+61", "Other"];

export function ContactEnquiryHub() {
  const [selectedCategory, setSelectedCategory] =
    useState<ContactEnquiryInput["enquiryCategory"]>("General enquiries");
  const [serverError, setServerError] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<{
    referenceId: string;
    deliveryMode: string;
  } | null>(null);
  const formStartedRef = useRef(false);

  const activeChannel =
    ENQUIRY_CHANNELS.find((item) => item.id === selectedCategory) ?? ENQUIRY_CHANNELS[0]!;

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<ContactEnquiryInput>({
    resolver: zodResolver(ContactEnquirySchema),
    defaultValues: {
      enquiryCategory: "General enquiries",
      fullName: "",
      email: "",
      organization: "",
      preferredContactMethod: "Work Email",
      phoneCountryCode: "+971",
      phoneNumber: "",
      message: "",
      consentAccepted: false,
      website: "",
    },
  });

  useEffect(() => {
    setValue("enquiryCategory", selectedCategory);
  }, [selectedCategory, setValue]);

  function markFormStart() {
    if (formStartedRef.current) return;
    formStartedRef.current = true;
    trackConversionEvent("contact_form_start", { enquiryCategory: selectedCategory });
  }

  async function onSubmit(values: ContactEnquiryInput) {
    setServerError(null);
    setConfirmation(null);

    try {
      const response = await fetch("/api/contact", {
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
          payload.error || "Unable to send your enquiry right now. Please email hi@bnav.site."
        );
        return;
      }

      trackConversionEvent("contact_form_submit", {
        enquiryCategory: values.enquiryCategory,
        preferredContactMethod: values.preferredContactMethod,
        deliveryMode: payload.deliveryMode,
      });

      setConfirmation({
        referenceId: payload.referenceId || "REQ-RECEIVED",
        deliveryMode: payload.deliveryMode || "recorded",
      });
      formStartedRef.current = false;
      reset({
        enquiryCategory: selectedCategory,
        fullName: "",
        email: "",
        organization: "",
        preferredContactMethod: "Work Email",
        phoneCountryCode: "+971",
        phoneNumber: "",
        message: "",
        consentAccepted: false,
        website: "",
      });
    } catch {
      setServerError(
        "A network error prevented delivery. Please check your connection or email hi@bnav.site."
      );
    }
  }

  return (
    <div className="space-y-10">
      <div
        className="grid gap-4 md:grid-cols-3"
        role="tablist"
        aria-label="Choose contact enquiry type"
      >
        {ENQUIRY_CHANNELS.map((channel) => {
          const isSelected = channel.id === activeChannel.id;
          const Icon =
            channel.id === "General enquiries"
              ? MessageSquare
              : channel.id === "Partnership enquiries"
                ? Handshake
                : Briefcase;

          return (
            <button
              key={channel.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              onClick={() => setSelectedCategory(channel.id)}
              className={cn(
                "flex flex-col items-start rounded-2xl border p-5 text-left",
                isSelected
                  ? "border-primary bg-primary text-primary-foreground shadow-sm"
                  : "border-border bg-card text-foreground hover:border-slate-300"
              )}
            >
              <div
                className={cn(
                  "mb-3 flex h-9 w-9 items-center justify-center rounded-lg border",
                  isSelected
                    ? "border-navy-700 bg-navy-800 text-gold-500"
                    : "border-gold-500/30 bg-gold-100 text-gold-700"
                )}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
              </div>
              <p className="text-sm font-semibold">{channel.title}</p>
              <p
                className={cn(
                  "mt-1 text-xs leading-relaxed",
                  isSelected ? "text-slate-300" : "text-muted-foreground"
                )}
              >
                {channel.description}
              </p>
            </button>
          );
        })}
      </div>

      <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
        <div className="space-y-5 lg:col-span-5">
          <Card>
            <CardContent className="space-y-4 p-6">
              <div className="flex items-start gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-gold-500/30 bg-gold-100 text-gold-700">
                  <Mail className="h-4 w-4" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                    Direct Support &amp; Advisory Contact
                  </p>
                  <a
                    href={`mailto:${SITE_CONFIG.contactEmail}`}
                    className="mt-0.5 inline-block text-sm font-semibold text-foreground hover:text-gold-700"
                  >
                    {SITE_CONFIG.contactEmail}
                  </a>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Use this address for general, partnership, privacy, or support requests.
                  </p>
                </div>
              </div>

              <div className="border-t border-border pt-4 text-xs leading-relaxed text-muted-foreground">
                <p className="flex items-center gap-1.5 font-semibold text-foreground">
                  <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
                  Ready to Start Setup Instead?
                </p>
                <p className="mt-1">
                  Begin the{" "}
                  <Link href="/start" className="font-semibold text-gold-700 underline">
                    Business Journey onboarding flow
                  </Link>{" "}
                  to create a workspace or qualify your setup pathway.
                </p>
              </div>
            </CardContent>
          </Card>

          <p className="text-xs leading-relaxed text-muted-foreground">
            Note: Messages sent through {SITE_CONFIG.name} are for general, partnership, and
            professional service enquiries and do not establish an attorney-client or registered tax
            advisory relationship.
          </p>
        </div>

        <div className="lg:col-span-7">
          <Card className="shadow-sm">
            <CardHeader>
              <CardTitle className="text-xl">{activeChannel.formTitle}</CardTitle>
              <CardDescription>{activeChannel.formDescription}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              {confirmation && (
                <Alert variant="success" className="space-y-1.5">
                  <div className="flex items-center gap-2 font-semibold">
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                    <span>Enquiry received (Reference: {confirmation.referenceId})</span>
                  </div>
                  <p className="text-xs text-navy-800">
                    {confirmation.deliveryMode === "webhook"
                      ? "Your enquiry has been forwarded to our team."
                      : "Your enquiry passed server validation and was recorded cleanly in our local development store."}
                  </p>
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
                  <label htmlFor="contact-hp-website">Leave empty</label>
                  <input
                    id="contact-hp-website"
                    tabIndex={-1}
                    autoComplete="off"
                    {...register("website")}
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="contact-category">Enquiry Type *</Label>
                    <Select id="contact-category" {...register("enquiryCategory")}>
                      {CONTACT_ENQUIRY_CATEGORIES.map((category) => (
                        <option key={category} value={category}>
                          {category}
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="contact-fullName">Full Name *</Label>
                    <Input
                      id="contact-fullName"
                      placeholder="Amira Al-Rashid"
                      aria-invalid={Boolean(errors.fullName)}
                      {...register("fullName")}
                    />
                    {errors.fullName && (
                      <p className="text-xs font-medium text-red-700">{errors.fullName.message}</p>
                    )}
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="contact-email">Work Email *</Label>
                    <Input
                      id="contact-email"
                      type="email"
                      placeholder="name@organization.com"
                      aria-invalid={Boolean(errors.email)}
                      {...register("email")}
                    />
                    {errors.email && (
                      <p className="text-xs font-medium text-red-700">{errors.email.message}</p>
                    )}
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="contact-organization">Organization (Optional)</Label>
                    <Input
                      id="contact-organization"
                      placeholder="Company or Firm Name"
                      {...register("organization")}
                    />
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="contact-phone">Phone with Country Code (Optional)</Label>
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
                        id="contact-phone"
                        type="tel"
                        placeholder="50 123 4567"
                        {...register("phoneNumber")}
                      />
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="contact-method">Preferred Contact Method (Optional)</Label>
                    <Select id="contact-method" {...register("preferredContactMethod")}>
                      {PREFERRED_CONTACT_METHODS.map((method) => (
                        <option key={method} value={method}>
                          {method}
                        </option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="contact-message">Message *</Label>
                  <Textarea
                    id="contact-message"
                    placeholder="Share details of your general, partnership, or professional service enquiry..."
                    aria-invalid={Boolean(errors.message)}
                    {...register("message")}
                  />
                  {errors.message && (
                    <p className="text-xs font-medium text-red-700">{errors.message.message}</p>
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
                      I consent to Dubai BizNavigator processing this enquiry in accordance with the{" "}
                      <Link href="/privacy" className="font-semibold text-gold-700 underline">
                        Privacy Policy
                      </Link>{" "}
                      and{" "}
                      <Link href="/disclaimer" className="font-semibold text-gold-700 underline">
                        Regulatory Disclaimer
                      </Link>
                      . Do not include confidential passport scans or credentials.
                    </span>
                  </label>
                  {errors.consentAccepted && (
                    <p className="text-xs font-medium text-red-700">
                      {errors.consentAccepted.message}
                    </p>
                  )}
                </div>

                <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:items-center sm:justify-between">
                  <Button type="submit" size="lg" disabled={isSubmitting}>
                    {isSubmitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Sending...
                      </>
                    ) : (
                      <>
                        <Send className="h-4 w-4" aria-hidden="true" />
                        Send Enquiry
                      </>
                    )}
                  </Button>
                  <p className="text-xs text-muted-foreground">
                    Server-validated &bull; Spam &amp; rate-limit protected
                  </p>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
