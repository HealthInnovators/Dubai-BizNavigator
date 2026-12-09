"use client";

import { useState } from "react";
import { CheckCircle2, Download, FileCheck2, FileUp, Lock, ShieldAlert } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import {
  approveRegistrationPayload,
  downloadRegistrationForm,
  executeRegistrationPayload,
  prepareRegistrationDossier,
  uploadRegistrationDocument,
  verifyUploadedDocument,
} from "@/services/bizClient";
import type { DocumentUploadResponse, HITLRegistrationPreviewResponse } from "@/types/platform";

export default function RegistrationPage() {
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [uploadedDocs, setUploadedDocs] = useState<DocumentUploadResponse[]>([]);
  const [targetAuthority, setTargetAuthority] = useState("DIC");
  const [licenceTrack, setLicenceTrack] = useState("Commercial / Tech");
  const [proposedCompanyName, setProposedCompanyName] = useState("");
  const [facilityRef, setFacilityRef] = useState("");
  const [preview, setPreview] = useState<HITLRegistrationPreviewResponse | null>(null);
  const [confirmApprove, setConfirmApprove] = useState(false);
  const [approvalNotes, setApprovalNotes] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !activeWorkspace) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setIsBusy(true);
    try {
      const uploaded = await uploadRegistrationDocument(activeWorkspace.id, file);
      setUploadedDocs((prev) => [uploaded, ...prev]);
      setStatusMsg(
        `Uploaded & extracted '${uploaded.file_name}' cleanly (AES-256 encrypted; zero missing-KYC inference).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Document upload failed");
    } finally {
      setIsBusy(false);
      e.target.value = "";
    }
  }

  async function handleVerifyDoc(doc: DocumentUploadResponse) {
    setErrorMsg(null);
    try {
      await verifyUploadedDocument(doc.document_id, {
        confirmed_fields: doc.extraction.extracted_fields,
        verified: true,
        notes: "Founder verified extracted metadata",
      });
      setUploadedDocs((prev) =>
        prev.map((d) => (d.document_id === doc.document_id ? { ...d, human_verified: true } : d))
      );
      setStatusMsg(`Document '${doc.file_name}' marked human-verified.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Document verification failed");
    }
  }

  async function handlePrepareDossier(e: React.FormEvent) {
    e.preventDefault();
    if (!activeWorkspace) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setIsBusy(true);
    try {
      const res = await prepareRegistrationDossier(activeWorkspace.id, {
        target_authority: targetAuthority,
        pathway: targetAuthority === "DET" ? "Mainland_DET" : "FreeZone",
        licence_track: licenceTrack,
        proposed_company_name: proposedCompanyName || activeWorkspace.name,
        ejari_or_facility_ref: facilityRef || undefined,
        supporting_document_ids: uploadedDocs.map((d) => d.document_id),
      });
      setPreview(res);
      setStatusMsg(`Registration preview generated for ${res.target_authority}.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Registration dossier preparation failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleApproveDossier() {
    if (!preview) return;
    if (!confirmApprove) {
      setErrorMsg("Please tick the explicit human review confirmation box first.");
      return;
    }
    setErrorMsg(null);
    setIsBusy(true);
    try {
      const updated = await approveRegistrationPayload(preview.payload_id, {
        authorized_by_user: true,
        notes: approvalNotes || "Founder verified payload and authorized export",
      });
      setPreview(updated);
      setStatusMsg(
        "HITL Gate 2 approved! Export execution unlocked (automated payments remain disabled)."
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "HITL approval failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleExecuteExport() {
    if (!preview) return;
    setErrorMsg(null);
    setIsBusy(true);
    try {
      const res = await executeRegistrationPayload(preview.payload_id, {
        attempt_automated_payment: false,
        confirmation_notes: "Export verified dossier package",
      });
      setStatusMsg(
        `Export ready (${res.submission_status}) for ${res.target_authority} (${res.official_portal_url}). Automated payments remain blocked.`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Dossier export execution failed");
    } finally {
      setIsBusy(false);
    }
  }

  return (
    <DashboardShell
      title="Registration Form Automation"
      description="Zero-inference passport/KYC extraction, authority schema validation, Gate 2 HITL review, and DOCX/PDF/Markdown export."
    >
      <div className="space-y-6">
        <WorkspaceSelectorBanner
          workspaces={workspaces}
          activeWorkspace={activeWorkspace}
          onSelect={selectWorkspace}
          isLoading={isLoading}
          error={error}
        />

        {errorMsg ? <Alert variant="destructive">{errorMsg}</Alert> : null}
        {statusMsg ? <Alert variant="success">{statusMsg}</Alert> : null}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Document Upload & Zero-Inference Verification */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <FileUp className="h-4 w-4 text-primary" />
                1. KYC & Supporting Document Extraction
              </CardTitle>
              <CardDescription>
                Upload PDF, DOCX, or scanned PNG/JPG. Missing identity fields are flagged explicitly
                — never guessed.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="rounded-lg border border-dashed border-border p-4 text-center">
                <Label htmlFor="kyc-upload" className="cursor-pointer space-y-2 block">
                  <span className="text-sm font-medium text-primary hover:underline">
                    Select Document to Upload (AES-256 Encrypted Storage)
                  </span>
                  <Input
                    id="kyc-upload"
                    type="file"
                    accept=".pdf,.docx,.doc,.png,.jpg,.jpeg,.txt"
                    disabled={!activeWorkspace || isBusy}
                    onChange={handleFileUpload}
                  />
                </Label>
              </div>

              <div className="space-y-3 text-xs">
                {uploadedDocs.map((doc) => (
                  <div
                    key={doc.document_id}
                    className="rounded-md border border-border p-3 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">{doc.file_name}</span>
                      <Badge variant={doc.human_verified ? "default" : "outline"}>
                        {doc.human_verified ? "Verified" : "Needs Verification"}
                      </Badge>
                    </div>
                    <div className="text-muted-foreground">
                      Type: {doc.extraction.document_type} · Confidence:{" "}
                      {(doc.extraction.confidence_score * 100).toFixed(0)}% · Algo:{" "}
                      {doc.encryption_alg}
                    </div>
                    {doc.extraction.missing_fields.length > 0 ? (
                      <div className="text-amber-300">
                        Missing Fields (un-inferred): {doc.extraction.missing_fields.join(", ")}
                      </div>
                    ) : null}
                    {!doc.human_verified ? (
                      <Button size="sm" variant="outline" onClick={() => handleVerifyDoc(doc)}>
                        Confirm Extracted Metadata
                      </Button>
                    ) : null}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Prepare Authority Forms */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <FileCheck2 className="h-4 w-4 text-primary" />
                2. Prepare Authority Submission Dossier
              </CardTitle>
              <CardDescription>
                Map verified workspace data into DET, DIC, DMCC, DIFC, or IFZA registration forms.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handlePrepareDossier} className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="reg-auth">Target Authority</Label>
                    <Select
                      id="reg-auth"
                      value={targetAuthority}
                      onChange={(e) => setTargetAuthority(e.target.value)}
                    >
                      <option value="DIC">Dubai Internet City (DIC)</option>
                      <option value="DET">Dubai Mainland (DET)</option>
                      <option value="DMCC">DMCC Free Zone</option>
                      <option value="DIFC">DIFC</option>
                      <option value="IFZA">IFZA</option>
                    </Select>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="reg-track">Licence Track</Label>
                    <Input
                      id="reg-track"
                      value={licenceTrack}
                      onChange={(e) => setLicenceTrack(e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="reg-name">Proposed Legal Name</Label>
                    <Input
                      id="reg-name"
                      placeholder={activeWorkspace?.name || "Crescent Cloud FZ-LLC"}
                      value={proposedCompanyName}
                      onChange={(e) => setProposedCompanyName(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="reg-facility">Ejari / Flexi-Desk Ref (Optional)</Label>
                    <Input
                      id="reg-facility"
                      placeholder="FLEXI-DIC-2026"
                      value={facilityRef}
                      onChange={(e) => setFacilityRef(e.target.value)}
                    />
                  </div>
                </div>
                <Button type="submit" disabled={!activeWorkspace || isBusy} className="w-full">
                  {isBusy ? "Generating Dossier..." : "Prepare Registration Preview"}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* HITL Gate 2 Review & Binary Export */}
        {preview ? (
          <Card className="border-amber-500/40">
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <ShieldAlert className="h-5 w-5 text-amber-400" />
                    3. Gate 2 Review & Export ({preview.target_authority})
                  </CardTitle>
                  <CardDescription>
                    Inspect every generated form, adapter validation check, and missing field before
                    export.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={preview.hitl_approved ? "default" : "outline"}>
                    {preview.hitl_approved ? "HITL Approved" : "Awaiting Gate 2 Approval"}
                  </Badge>
                  <Badge variant="secondary" className="gap-1">
                    <Lock className="h-3 w-3" />
                    Automated Payment Blocked
                  </Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {preview.missing_fields.length > 0 ? (
                <Alert variant="destructive">
                  Missing fields detected: {preview.missing_fields.join(", ")}
                </Alert>
              ) : (
                <Alert variant="success">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4" />
                    Authority adapter validation:{" "}
                    {preview.adapter_validation.valid ? "Valid" : "Needs attention"}
                  </span>
                </Alert>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                {[
                  {
                    code: "trade_name",
                    title: "Trade Name Reservation Form",
                    data: preview.generated_forms.trade_name_reservation_form,
                  },
                  {
                    code: "initial_approval",
                    title: "Initial Approval Application",
                    data: preview.generated_forms.initial_approval_application,
                  },
                  {
                    code: "shareholding_ubo",
                    title: "Shareholding & UBO Declaration",
                    data: preview.generated_forms.shareholding_and_ubo_declaration,
                  },
                  {
                    code: "moa_sheet",
                    title: "MOA Preparation Sheet",
                    data: preview.generated_forms.moa_preparation_data,
                  },
                ].map((form) => (
                  <div
                    key={form.code}
                    className="max-h-60 overflow-auto rounded-md border border-border bg-muted/20 p-3 text-xs"
                  >
                    <div className="mb-1.5 font-semibold text-primary">
                      {form.title} ({preview.generated_forms.target_authority})
                    </div>
                    <pre className="whitespace-pre-wrap font-mono text-[11px] text-muted-foreground">
                      {JSON.stringify(form.data, null, 2)}
                    </pre>
                  </div>
                ))}
              </div>
              {preview.generated_forms.registration_checklist?.length ? (
                <div className="rounded-md border border-border bg-muted/10 p-3 text-xs space-y-1">
                  <div className="font-semibold text-primary">Authority Filing Checklist</div>
                  {preview.generated_forms.registration_checklist.map((item, idx) => (
                    <div key={idx} className="text-muted-foreground">
                      {item}
                    </div>
                  ))}
                </div>
              ) : null}

              {!preview.hitl_approved ? (
                <div className="space-y-3 rounded-lg border border-border bg-background/60 p-4">
                  <Input
                    placeholder="Approval notes (e.g. Verified trade name candidates & cap table)"
                    value={approvalNotes}
                    onChange={(e) => setApprovalNotes(e.target.value)}
                  />
                  <label className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={confirmApprove}
                      onChange={(e) => setConfirmApprove(e.target.checked)}
                    />
                    <span>
                      I confirm the registration forms contain accurate, human-verified identity
                      data. Automated authority fee payments remain strictly blocked.
                    </span>
                  </label>
                  <Button type="button" onClick={handleApproveDossier} disabled={isBusy}>
                    Approve Gate 2 Dossier
                  </Button>
                </div>
              ) : (
                <div className="flex flex-wrap items-center gap-3">
                  <Button type="button" onClick={handleExecuteExport} disabled={isBusy}>
                    Finalize & Validate Export Hand-off
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    className="gap-1.5"
                    onClick={() => downloadRegistrationForm(preview.payload_id, "docx")}
                  >
                    <Download className="h-4 w-4" />
                    Download DOCX
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    className="gap-1.5"
                    onClick={() => downloadRegistrationForm(preview.payload_id, "pdf")}
                  >
                    <Download className="h-4 w-4" />
                    Download PDF
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    className="gap-1.5"
                    onClick={() => downloadRegistrationForm(preview.payload_id, "markdown")}
                  >
                    <Download className="h-4 w-4" />
                    Download Markdown
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        ) : null}
      </div>
    </DashboardShell>
  );
}
