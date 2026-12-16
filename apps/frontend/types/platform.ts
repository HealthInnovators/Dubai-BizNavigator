export interface ShareholderEntry {
  holder_name: string;
  holder_type: "individual" | "corporate";
  ownership_percentage: number;
  nationality: string;
}

export interface BankingRequirementsInput {
  preferred_bank_tier: "digital" | "tier1_uae" | "international";
  multi_currency_needed: boolean;
  international_wires: boolean;
  high_volume_fx: boolean;
  corporate_cards_needed: boolean;
  merchant_acquiring_needed: boolean;
}

export interface BusinessIntakeProfile {
  proposed_company_name: string;
  industry_sector: string;
  business_description: string;
  business_activity: string;
  additional_activities: string[];
  revenue_model: "B2B" | "B2C" | "B2G" | "B2B2C" | "hybrid" | "";
  saas_or_marketplace_model:
    | "saas"
    | "marketplace"
    | "services"
    | "trading"
    | "commodities"
    | "fintech_platform"
    | "ecommerce"
    | "consultancy"
    | "holding"
    | "other"
    | "";
  target_customers: string[];
  uae_local_market_required: boolean;
  international_trading_required: boolean;
  expected_annual_revenue_aed: number | null;
  number_of_founders: number | null;
  shareholding_structure: ShareholderEntry[];
  number_of_employees: number | null;
  visa_requirements: number;
  office_requirements:
    | "virtual_instant"
    | "flexi_desk"
    | "coworking"
    | "serviced_office"
    | "physical_lease"
    | "warehouse";
  available_capital_aed: number | null;
  preferred_setup_budget_aed: number | null;
  banking_requirements: BankingRequirementsInput;
  last_saved_step: string;
  requires_external_regulatory_approval: boolean;
  requires_gov_tenders: boolean;
  physical_storefront_required: boolean;
}

export interface SavedIntakeResponse {
  workspace_id: string;
  tenant_id: string;
  profile: BusinessIntakeProfile;
  is_complete: boolean;
  completion_percentage: number;
  missing_fields: string[];
  last_saved_step: string;
  updated_at: string;
}

export interface ScoringWeights {
  business_activity_compatibility: number;
  target_market_alignment: number;
  ownership_requirements: number;
  visa_requirements: number;
  office_requirements: number;
  estimated_setup_costs: number;
  tax_implications: number;
  operational_flexibility: number;
  mainland_trading_restrictions: number;
  banking_readiness: number;
  regulatory_complexity: number;
}

export interface CriterionScoreDetail {
  criterion: string;
  weight: number;
  raw_score: number;
  weighted_contribution: number;
  evidence: string[];
  assumptions: string[];
  formula_explanation: string;
}

export interface FeeLineItem {
  label: string;
  category: string;
  amount_min_aed: number;
  amount_max_aed: number;
  attribution: string;
  source_url?: string | null;
}

export interface EvaluatedJurisdictionResult {
  option_code: string;
  authority_code: string;
  authority_name: string;
  jurisdiction_type: "Mainland_DET" | "FreeZone";
  entity_structure: string;
  licence_type: string;
  det_pathway: string | null;
  eligible: boolean;
  eligibility_reason: string;
  weighted_total_score: number;
  criteria_breakdown: CriterionScoreDetail[];
  fee_items: FeeLineItem[];
  official_fees_aed_min: number;
  official_fees_aed_max: number;
  third_party_fees_aed_min: number;
  third_party_fees_aed_max: number;
  internal_estimates_aed_min: number;
  internal_estimates_aed_max: number;
  estimated_total_aed_min: number;
  estimated_total_aed_max: number;
  visa_capacity: number;
  office_requirement: string;
  expected_processing_timeline: string;
  tax_considerations: string;
  trading_restrictions: string;
  advantages: string[];
  disadvantages: string[];
  official_url: string;
}

export interface RegulatoryCitation {
  source_name?: string;
  source_url?: string;
  title?: string;
  url?: string;
  authority: string;
  excerpt?: string;
  summary?: string;
  verified_at?: string;
}

export interface LicensingAnalysisReport {
  recommended_jurisdiction: string;
  recommended_authority: string;
  recommended_pathway: "Mainland_DET" | "FreeZone";
  recommended_licence_type: string;
  alternative_jurisdictions: string[];
  eligible_activities: string[];
  option_evaluations: EvaluatedJurisdictionResult[];
  estimated_setup_cost_range: Record<string, unknown>;
  visa_capacity: number;
  office_requirements: string;
  expected_processing_timeline: string;
  tax_considerations: string;
  trading_restrictions: string;
  advantages: string[];
  disadvantages: string[];
  supporting_citations: RegulatoryCitation[];
  weights_used: Record<string, number>;
  recommendation_explanation: string;
  trade_offs_accepted: string[];
  markdown_matrix: string;
  evaluated_at: string;
}

export interface PersistedLicensingRecommendationResponse {
  recommendation_id: string;
  workspace_id: string;
  recommendation_version: number;
  recommended_authority: string;
  pathway: string;
  licence_type: string;
  confidence_score: number;
  selected_jurisdiction: string | null;
  selected_licence_type: string | null;
  user_decision: string | null;
  decision_timestamp: string | null;
  can_proceed_to_registration: boolean;
  report: LicensingAnalysisReport;
  created_at: string;
}

export interface TrustedSourceResponse {
  source_key: string;
  authority: string;
  jurisdiction: string;
  base_url: string;
  domain: string;
  category_tags: string[];
  applicable_sectors: string[];
  scope_note: string;
  monitoring_enabled: boolean;
  is_official: boolean;
  priority: number;
}

export interface StructuredRegulatoryFindings {
  question: string;
  identified_authorities: string[];
  verified_citations: RegulatoryCitation[];
  authoritative_recommendations: string[];
  auditor_verdict?: {
    verdict: string;
    quality_score?: number;
  } | null;
}

export interface KnowledgeBaseChunkHit {
  chunk_id: string;
  document_version_id: string | null;
  source_authority: string;
  document_title: string;
  jurisdiction: string;
  version: string;
  is_current: boolean;
  official_source_url: string;
  publication_date: string | null;
  effective_date: string | null;
  last_verified_at: string | null;
  applicable_activities: string[];
  similarity_score: number;
  content: string;
}

export interface RegulatoryAlertResponse {
  id: string;
  workspace_id: string;
  update_id: string | null;
  authority: string;
  change_summary: string;
  effective_date: string | null;
  source_url: string;
  change_category: string;
  significance: string;
  review_required: boolean;
  review_status: string;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  preserves_approved_payloads: boolean;
  created_at: string;
}

export interface DocumentUploadResponse {
  document_id: string;
  workspace_id: string;
  file_name: string;
  content_type: string;
  byte_size: number;
  s3_bucket: string;
  s3_object_key: string;
  sha256_checksum: string;
  encryption_alg: string;
  is_sensitive_kyc: boolean;
  human_verified: boolean;
  extraction: {
    document_type: string;
    confidence_score: number;
    requires_human_verification: boolean;
    extracted_fields: Record<string, unknown>;
    missing_fields: string[];
    warnings: string[];
  };
  created_at: string;
}

export interface HITLRegistrationPreviewResponse {
  payload_id: string;
  workspace_id: string;
  target_authority: string;
  authority_capabilities: Record<string, unknown>;
  complete_payload: Record<string, unknown>;
  missing_fields: string[];
  supporting_documents: Array<Record<string, unknown>>;
  adapter_validation: {
    valid: boolean;
    missing_fields: string[];
    warnings: string[];
  };
  generated_forms: {
    target_authority: string;
    trade_name_reservation_form: Record<string, unknown>;
    initial_approval_application: Record<string, unknown>;
    shareholding_and_ubo_declaration: Record<string, unknown>;
    moa_preparation_data: Record<string, unknown>;
    registration_checklist: string[];
    downloadable_files: Record<string, string>;
    submission_notice?: string;
  };
  submission_status: string;
  hitl_approved: boolean;
  approved_at: string | null;
  payment_execution_blocked: boolean;
  requires_explicit_approval: boolean;
}

export interface ExecuteRegistrationResponse {
  payload_id: string;
  target_authority: string;
  submission_mode: string;
  submission_status: string;
  hitl_verified_at_execution: boolean;
  payment_execution_blocked: boolean;
  official_portal_url: string;
  download_urls: Record<string, string>;
}

export interface BankingPartnerSummary {
  capabilities: {
    partner_code: string;
    display_name: string;
    integration_mode: string;
    supports_digital_onboarding: boolean;
    typical_onboarding_days: string;
    supports_multi_currency: boolean;
    notes: string;
  };
  requirements: Array<{
    category: string;
    requirement_name: string;
    required: boolean;
    description: string;
    evidence_hint: string;
  }>;
}

export interface FinancialAssumptions {
  initial_capital_aed: number;
  month_1_revenue_aed: number;
  monthly_revenue_growth_rate: number;
  cogs_pct_of_revenue: number;
  monthly_payroll_aed: number;
  monthly_rent_aed: number;
  annual_licensing_expense_aed: number;
  monthly_other_opex_aed: number;
  ar_days: number;
  ap_days: number;
  staff_headcount: number;
  assumption_sources: Record<string, "user_provided" | "ai_assumed">;
}

export interface MonthlyFinancialDetail {
  month: number;
  revenue_aed: number;
  cost_of_goods_sold_aed: number;
  gross_profit_aed: number;
  payroll_aed: number;
  rent_aed: number;
  licensing_expenses_aed: number;
  other_opex_aed: number;
  total_operating_expenses_aed: number;
  net_profit_loss_aed: number;
  accounts_receivable_aed: number;
  accounts_payable_aed: number;
  working_capital_aed: number;
  net_cash_flow_aed: number;
  closing_cash_balance_aed: number;
}

export interface FinancialModelResult {
  assumptions: FinancialAssumptions;
  monthly: MonthlyFinancialDetail[];
  annual_revenue_aed: number;
  annual_cogs_aed: number;
  annual_gross_profit_aed: number;
  annual_payroll_aed: number;
  annual_rent_aed: number;
  annual_licensing_expenses_aed: number;
  annual_other_opex_aed: number;
  annual_operating_expenses_aed: number;
  annual_net_profit_loss_aed: number;
  ending_working_capital_aed: number;
  ending_cash_balance_aed: number;
  mathematically_consistent: boolean;
  consistency_notes: string[];
}

export interface PersistedFinancialProjectionResponse {
  projection_id: string;
  business_plan_id: string;
  workspace_id: string;
  model: FinancialModelResult;
  created_at: string;
}

export interface BankingReadinessReport {
  partner_code: string;
  partner_display_name: string;
  readiness_score: number;
  score_methodology_disclaimer: string;
  is_bank_approval_probability: boolean;
  dimensions: Array<{
    dimension: string;
    weight: number;
    raw_score: number;
    weighted_contribution: number;
    evidence: string[];
    missing_items: string[];
  }>;
  missing_items: string[];
  recommended_partners: string[];
}

export interface BankReadyBusinessPlan {
  title: string;
  sections: Record<string, string>;
  markdown: string;
  financial_summary: Record<string, unknown>;
}

export interface BankingPackageResponse {
  package_id: string;
  assessment_id: string;
  business_plan_id: string;
  projection_id: string;
  workspace_id: string;
  partner_code: string;
  readiness_report: BankingReadinessReport;
  business_plan: BankReadyBusinessPlan;
  financial_model: FinancialModelResult;
  hitl_approved: boolean;
  approved_partner_integration: boolean;
  transaction_execution_blocked: boolean;
  submission_status: string;
  approved_at: string | null;
}

export interface SubmitBankingPackageResponse {
  package_id: string;
  submission_status: string;
  sandbox_reference_id: string;
  transaction_executed: boolean;
  message: string;
}

export interface ComplianceDomainReport {
  vat: {
    status: string;
    applicable_rate: number;
    mandatory_threshold_aed: number;
    voluntary_threshold_aed: number;
    evaluated_revenue_aed: number;
    verification_status: string;
    explanation: string;
    official_source_url: string;
  };
  corporate_tax: {
    tax_registration_required: boolean;
    estimated_taxable_income_aed: number;
    applicable_tax_rate: number;
    qfzp_eligible: boolean;
    qfzp_failed_conditions: string[];
    small_business_relief_eligible: boolean;
    filing_deadline: string;
    filing_obligations: string[];
    recordkeeping_obligations: string[];
    payment_obligations: string[];
    exemptions_applied: string[];
    explanation: string;
    official_source_url: string;
  };
}

export interface PersistedComplianceAssessmentSummary {
  assessment_id: string;
  requirement_id: string;
  workspace_id: string;
  domain_category: string;
  assessment_version: number;
  status: string;
  official_verified: boolean;
  is_historical_preserved: boolean;
  citation_urls: string[];
  notes: string;
  details_json: Record<string, unknown>;
  assessed_at: string;
}

export interface WorkspaceCalendarItemResponse {
  deadline_id: string;
  workspace_id: string;
  requirement_id: string | null;
  title: string;
  requirement_text: string;
  responsible_party: string;
  due_date: string;
  status: string;
  applicable_authority: string;
  evidence_source_url: string;
  reminder_schedule: number[];
  notify_email: boolean;
  notify_in_app: boolean;
  last_notified_at: string | null;
}

export interface WorkspaceComplianceAssessmentResponse {
  workspace_id: string;
  assessment_version: number;
  report: ComplianceDomainReport;
  persisted_assessments: PersistedComplianceAssessmentSummary[];
  calendar_entries: Array<Record<string, unknown>>;
}

export interface CalendarNotificationDispatchResponse {
  workspace_id: string;
  deadlines_checked: number;
  emails_sent: number;
  in_app_alerts_created: number;
  notified_deadline_titles: string[];
}

export interface ObservabilityMetricsResponse {
  langfuse_enabled: boolean;
  langfuse_degraded: boolean;
  langfuse_auth_ok: boolean;
  langsmith_tracing: string;
  langsmith_otel_enabled: string;
  kpis: Record<string, unknown>;
  target_benchmarks: Record<string, unknown>;
}

export interface WorkflowSessionState {
  session_id: string;
  tenant_id: string;
  workflow_id?: string | null;
  pending_gate?: {
    gate_id: string;
    gate_type: "jurisdiction_lock" | "submission_signoff";
  } | null;
  phase?: string | null;
  step_count?: number;
  licensing_recommendation?: Record<string, unknown> | null;
  regulatory_research?: {
    citations?: RegulatoryCitation[];
    [key: string]: unknown;
  } | null;
  registration_payload?: Record<string, unknown> | null;
  banking_readiness?: Record<string, unknown> | null;
  audit_report?: Record<string, unknown> | null;
  artifact_manifest?: Array<Record<string, unknown>>;
  vfs_files?: Record<string, string>;
  error?: Record<string, unknown> | null;
  status?: string;
  current_stage?: string;
  waiting_for_approval?: boolean;
  hitl_gate?: string | null;
  hitl_preview?: Record<string, unknown> | null;
  subagent_states?: Record<string, string>;
  artifacts?: Array<{
    path: string;
    title?: string;
    summary?: string;
    content?: string;
  }>;
  citations?: RegulatoryCitation[];
  [key: string]: unknown;
}
