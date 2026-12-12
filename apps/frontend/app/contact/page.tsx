"use client";

import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { PublicShell } from "@/components/layout/PublicShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

const ContactSchema = z.object({
  fullName: z.string().min(2, "Please enter your full name"),
  email: z.string().email("Please provide a valid work email"),
  company: z.string().min(2, "Please provide your organization or venture name"),
  jurisdictionInterest: z.string().min(2),
  message: z.string().min(10, "Please describe your Dubai setup or advisory inquiry"),
});

type ContactFormValues = z.infer<typeof ContactSchema>;

export default function ContactPage() {
  const [submitted, setSubmitted] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ContactFormValues>({
    resolver: zodResolver(ContactSchema),
    defaultValues: {
      fullName: "",
      email: "",
      company: "",
      jurisdictionInterest: "Mainland DET vs Free Zone Comparison",
      message: "",
    },
  });

  function onSubmit() {
    setSubmitted(true);
    reset();
  }

  return (
    <PublicShell>
      <div className="mx-auto max-w-3xl px-6 py-16 space-y-8">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold tracking-tight">Contact Our Enterprise Team</h1>
          <p className="text-sm text-muted-foreground">
            Questions on multi-entity UAE expansion, corporate compliance governance, or dedicated
            deployments? Send us a message below.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Advisory Inquiry</CardTitle>
            <CardDescription className="text-xs">
              Validated client inquiry form powered by React Hook Form &amp; Zod.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {submitted && (
              <Alert variant="success" className="mb-5">
                Inquiry recorded. For immediate self-serve setup modeling, create a workspace to run
                licensing analysis and regulatory verification directly.
              </Alert>
            )}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="fullName">Full Name</Label>
                  <Input id="fullName" {...register("fullName")} placeholder="Nadia Al-Mansoor" />
                  {errors.fullName && (
                    <p className="text-xs text-red-400">{errors.fullName.message}</p>
                  )}
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="email">Work Email</Label>
                  <Input
                    id="email"
                    type="email"
                    {...register("email")}
                    placeholder="founder@venture.ae"
                  />
                  {errors.email && <p className="text-xs text-red-400">{errors.email.message}</p>}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="company">Company / Venture Name</Label>
                  <Input id="company" {...register("company")} placeholder="DesertPulse Tech" />
                  {errors.company && (
                    <p className="text-xs text-red-400">{errors.company.message}</p>
                  )}
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="jurisdictionInterest">Primary Topic</Label>
                  <Input id="jurisdictionInterest" {...register("jurisdictionInterest")} />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="message">Message</Label>
                <Textarea
                  id="message"
                  {...register("message")}
                  placeholder="Share target business activity, planned UAE staffing, and timeline..."
                />
                {errors.message && <p className="text-xs text-red-400">{errors.message.message}</p>}
              </div>

              <Button type="submit" disabled={isSubmitting}>
                Send Inquiry
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </PublicShell>
  );
}
