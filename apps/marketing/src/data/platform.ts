export interface OfficialSource {
  name: string;
  authority: string;
  url: string;
  scope: string;
}

export interface PlatformCapabilityModule {
  id: string;
  category: string;
  title: string;
  summary: string;
  details: string[];
}

export interface JourneyTimelineStep {
  step: string;
  title: string;
  summary: string;
  whatUserDoes: string;
  whatPlatformDoes: string;
  aiAgentInvolved: string;
  outputUserReceives: string;
  demoLabel: string;
  demoHighlights: string[];
  outcome: string;
  humanControl: string;
  isCheckpoint?: boolean;
}

export interface CustomerAgentProfile {
  id: string;
  name: string;
  roleLabel: string;
  whatItDoes: string;
  responsibilities: string[];
  exampleTasks: string[];
  informationUsed: string[];
  outputsProduced: string[];
  howItCollaborates: string;
  safeguard: string;
}

export interface AgentFlowStage {
  id: string;
  label: string;
  actor: string;
  actionSummary: string;
  evidenceOrOutput: string;
  isCheckpoint?: boolean;
}

export interface PathwayProfile {
  id:
    | "mainland-instant"
    | "mainland-normal"
    | "freezone-dmcc-dic"
    | "freezone-difc"
    | "freezone-ifza";
  label: string;
  jurisdictionType: "Dubai Mainland" | "Dubai Free Zone";
  authorityName: string;
  bestFor: string;
  ownershipRule: string;
  uaeMarketAccess: string;
  officeRequirement: string;
  considerations: string[];
  officialUrl: string;
  officialUrlLabel: string;
}

export interface FAQItem {
  id: string;
  question: string;
  answer: string;
}

export const CORE_BRAND_MESSAGING = {
  positioningStatement:
    "For international entrepreneurs, startup founders, investors, and growing businesses establishing operations in Dubai, Dubai BizNavigator turns fragmented regulatory research, licensing comparisons, incorporation paperwork, corporate banking preparation, and compliance planning into one structured, guided journey.",
  oneLineDescription:
    "From choosing the right business setup pathway to navigating licensing, documentation, and banking readiness, Dubai BizNavigator brings intelligent guidance and coordinated AI execution into one platform.",
  heroHeadline: "Your Smarter Path to Starting a Business in Dubai.",
  heroSubheadline:
    "From choosing the right business setup pathway to navigating licensing, documentation, and banking readiness, Dubai BizNavigator brings intelligent guidance and coordinated AI execution into one platform.",
} as const;

export const OFFICIAL_UAE_SOURCES: OfficialSource[] = [
  {
    name: "Dubai Department of Economy & Tourism (DET)",
    authority: "Mainland Licensing & Business Activities",
    url: "https://www.dubaidet.gov.ae/en/licences-and-permits/business-licensing",
    scope:
      "Mainland Normal & Instant Licence pathways, commercial activities, and trade name rules.",
  },
  {
    name: "Invest in Dubai",
    authority: "Official Dubai Business Setup Portal",
    url: "https://www.investindubai.gov.ae/en/business-setup/mainland-companies",
    scope: "Mainland company legal forms, ownership rules, and initial approval steps.",
  },
  {
    name: "DMCC Free Zone",
    authority: "Dubai Multi Commodities Centre",
    url: "https://dmcc.ae/",
    scope: "Free Zone licensing categories, commodities/B2B trading, and office options.",
  },
  {
    name: "Dubai Internet City (DDA)",
    authority: "Dubai Development Authority",
    url: "https://dic.ae/",
    scope: "Technology, software, and digital media ecosystem licensing.",
  },
  {
    name: "DIFC & DFSA",
    authority: "Dubai International Financial Centre",
    url: "https://www.difc.ae/",
    scope:
      "Common-law jurisdiction for fintech, regulated financial services, and holding vehicles.",
  },
  {
    name: "UAE Federal Tax Authority (FTA)",
    authority: "Corporate Tax & VAT Administration",
    url: "https://tax.gov.ae/en/",
    scope: "UAE Corporate Tax (9% / verified QFZP rules) and VAT registration thresholds.",
  },
  {
    name: "UAE Ministry of Economy (MoEC)",
    authority: "UBO, AML & Commercial Compliance",
    url: "https://www.moec.gov.ae/en/",
    scope: "Ultimate Beneficial Ownership (UBO), ESR notices, and AML/DNFBP obligations.",
  },
  {
    name: "Official UAE Government Portal",
    authority: "Federal Legislation & Residency",
    url: "https://u.ae/en/information-and-services/business",
    scope: "Federal commercial updates, investor residency pathways, and data-protection law.",
  },
];

export const CUSTOMER_PAIN_POINTS: { title: string; detail: string }[] = [
  {
    title: "Too many business setup options",
    detail:
      "Evaluating Dubai Mainland alongside dozens of Free Zones without a consistent comparison framework creates early decision paralysis.",
  },
  {
    title: "Unclear licensing requirements",
    detail:
      "Commercial activity rules, premises criteria, and external regulator clearances vary widely across authorities.",
  },
  {
    title: "Fragmented information",
    detail:
      "Critical licensing, tax, and beneficial-ownership guidance is scattered across portals, brochures, and unverified summaries.",
  },
  {
    title: "Complex documentation",
    detail:
      "Trade name requests, shareholding sheets, UBO declarations, and memorandum inputs demand careful alignment across forms.",
  },
  {
    title: "Difficulty understanding banking requirements",
    detail:
      "New businesses often hit delays because business plans, source-of-funds explanations, and counterparty profiles lack structure.",
  },
  {
    title: "Multiple service providers & disconnected processes",
    detail:
      "Coordinating separate consultants, form preparers, and advisors forces founders to repeat details across disconnected steps.",
  },
  {
    title: "Ongoing compliance uncertainty",
    detail:
      "Post-launch obligations across UAE Corporate Tax, VAT registration thresholds, and license renewals are easy to miss without tracking.",
  },
];

export const SOLUTION_PILLARS: { title: string; summary: string; outcome: string }[] = [
  {
    title: "Official-Source Research",
    summary:
      "Gathers licensing, tax, and establishment rules directly from verified UAE authority portals.",
    outcome: "Replaces conflicting third-party summaries with transparent references.",
  },
  {
    title: "Structured Recommendations",
    summary:
      "Benchmarks Mainland and Free Zone pathways against your business model, customers, and visa needs.",
    outcome: "Shows clear trade-offs and separated fee attribution before you decide.",
  },
  {
    title: "Guided Document Preparation",
    summary:
      "Organizes registration packs, UBO inputs, 17-section business plans, and 12-month financial projections.",
    outcome: "Flags missing identity details transparently rather than guessing values.",
  },
  {
    title: "Coordinated Workflow Management",
    summary:
      "Connects every stage inside one workspace with explicit human approval checkpoints and compliance reminders.",
    outcome: "Keeps progress visible and consequential actions under your control.",
  },
];

export const HOME_FIVE_STEPS: {
  step: string;
  title: string;
  summary: string;
  checkpoint?: boolean;
}[] = [
  {
    step: "01",
    title: "Share your business idea",
    summary:
      "Describe what your venture builds or delivers, who your customers are, and where you plan to operate.",
  },
  {
    step: "02",
    title: "Build your business profile",
    summary:
      "Capture shareholding, expected UAE visas, office preference, and capital parameters with save-and-resume persistence.",
  },
  {
    step: "03",
    title: "Explore your setup strategy",
    summary:
      "Compare Dubai Mainland and Free Zone pathways with official portal citations and itemized fee visibility.",
  },
  {
    step: "04",
    title: "Review recommendations and approve actions",
    summary:
      "Confirm your target jurisdiction, inspect prepared filing & banking packs, and explicitly authorize next steps.",
    checkpoint: true,
  },
  {
    step: "05",
    title: "Track your business setup journey",
    summary:
      "Monitor preparation milestones, compliance calendar dates, and regulatory change alerts from one workspace.",
  },
];

export const HOME_SIX_CAPABILITIES: {
  id: string;
  title: string;
  description: string;
  highlight: string;
}[] = [
  {
    id: "setup-strategy",
    title: "Business setup strategy",
    description:
      "Compare Dubai Mainland (Normal and Instant tracks) alongside specialist Free Zones using transparent weighted criteria.",
    highlight: "Tailored to customer market, team size, and premises rules",
  },
  {
    id: "licensing-research",
    title: "Licensing research",
    description:
      "Identify relevant commercial and professional business activities plus external regulator approvals early.",
    highlight: "Grounded in official DET and Free Zone licensing portals",
  },
  {
    id: "regulatory-intelligence",
    title: "Regulatory intelligence",
    description:
      "Access verifiable rules on UAE Corporate Tax, VAT thresholds, UBO registers, and zone updates with change alerts.",
    highlight: "Surface updates for review without overwriting approved files",
  },
  {
    id: "document-preparation",
    title: "Document preparation",
    description:
      "Compile Trade Name, Initial Approval, UBO, and MOA preparation packs from uploaded PDF, DOCX, and image records.",
    highlight: "Flags missing fields clearly instead of inventing identity details",
  },
  {
    id: "banking-readiness",
    title: "Banking readiness",
    description:
      "Organize 13-category KYB checklists, a 17-section business plan, and editable 12-month financial projections.",
    highlight: "Structured preparation without implying bank account outcomes",
  },
  {
    id: "compliance-tracking",
    title: "Compliance tracking",
    description:
      "Maintain an actionable workspace calendar covering tax filings, UBO updates, and annual license renewals.",
    highlight: "Timely workspace and email reminders after setup",
  },
];

export const TRUST_AND_SECURITY_PRINCIPLES: { title: string; summary: string }[] = [
  {
    title: "Evidence-based recommendations",
    summary:
      "Pathway comparisons and setup guidance rely on structured scoring criteria and verified UAE rules rather than opaque guesswork.",
  },
  {
    title: "Transparent sources",
    summary:
      "Regulatory statements include links to official UAE portals such as Dubai DET, Invest in Dubai, Free Zone authorities, FTA, and MoEC.",
  },
  {
    title: "Human approval for consequential actions",
    summary:
      "Mandatory checkpoints pause execution before locking jurisdictions or exporting dossiers — automated filings and payments remain blocked.",
  },
  {
    title: "Secure information handling",
    summary:
      "Organizations operate inside isolated workspaces with encrypted document storage and automatic masking of passport numbers, Emirates IDs, and IBANs.",
  },
  {
    title: "Clear visibility into workflow progress",
    summary:
      "Track what each specialist agent has checked, what documents are drafted, and which founder items still require confirmation.",
  },
];

export const PLATFORM_CAPABILITIES: PlatformCapabilityModule[] = [
  {
    id: "setup-intelligence",
    category: "01 / Intake & Context",
    title: "Business Setup Intelligence",
    summary:
      "Capture your commercial vision, target geography, ownership structure, visa headcount, and capital profile inside a 9-step save-and-resume workspace.",
    details: [
      "Saves incomplete drafts cleanly so founders can refine inputs over time",
      "Carries validated venture preferences across licensing, banking, and tax stages",
      "Maintains organization-isolated workspaces for multi-entity planning",
    ],
  },
  {
    id: "licensing-strategy",
    category: "02 / Jurisdiction Modeling",
    title: "Licensing Strategy",
    summary:
      "Evaluate Dubai Mainland (DET Normal & Instant Licence tracks) alongside DMCC, DIFC, Dubai Internet City, IFZA, and Dubai CommerCity across 11 weighted criteria.",
    details: [
      "Transparently separates official authority fees from operational estimates",
      "Flags activities requiring external ministry or sector approvals",
      "Requires explicit founder selection before advancing to document prep",
    ],
  },
  {
    id: "regulatory-research",
    category: "03 / Official Verification",
    title: "Regulatory Research",
    summary:
      "Cross-check rules against official UAE licensing, tax, and commercial authorities, backed by versioned regulatory snapshots and reviewable change alerts.",
    details: [
      "Restricted to official UAE government and Free Zone domains",
      "Preserves historical versions of changed rules for audit clarity",
      "Alerts workspace owners without altering previously approved drafts",
    ],
  },
  {
    id: "document-preparation",
    category: "04 / Incorporation Packs",
    title: "Document Preparation",
    summary:
      "Extract verified founder metadata from PDF, DOCX, and scanned uploads while compiling structured Trade Name, Initial Approval, UBO (109/2023), and MOA packs.",
    details: [
      "Strict zero-guessing safeguard flags missing identity fields transparently",
      "Tailored packs for DET, DMCC, DIFC, and Dubai Internet City workflows",
      "Downloadable DOCX, PDF, and Markdown dossiers under user sign-off",
    ],
  },
  {
    id: "banking-readiness",
    category: "05 / Institutional KYB",
    title: "Banking Readiness",
    summary:
      "Organize 13 categories of corporate banking documentation, score readiness across 8 criteria, draft a 17-section business plan, and build 12-month financials.",
    details: [
      "Separates founder-provided assumptions from planning baseline estimates",
      "Generates multi-page PDF business plans aligned with bank onboarding expectations",
      "Partner connectors operate strictly in preparation/sandbox mode until authorized",
    ],
  },
  {
    id: "compliance-monitoring",
    category: "06 / Post-Setup Duties",
    title: "Compliance Monitoring",
    summary:
      "Assess UAE Corporate Tax, VAT thresholds (AED 375k / 187.5k), UBO registers, AML duties, and renewal schedules inside an actionable compliance calendar.",
    details: [
      "Evaluates 9% Corporate Tax alongside verified Qualifying Free Zone conditions",
      "Sends timely in-app and email reminders for key statutory deadlines",
      "Keeps historical compliance assessments intact when rules evolve",
    ],
  },
  {
    id: "journey-management",
    category: "07 / Execution Control",
    title: "Business Journey Management",
    summary:
      "Track live workflow progress, inspect source citations, manage generated artifacts, invite collaborators with role-based permissions, and approve critical gates.",
    details: [
      "Unified execution log showing milestones, artifacts, and human approvals",
      "Role-based team sharing across founders, legal reviewers, and advisors",
      "Permanently blocks automated government portal payments or unapproved filings",
    ],
  },
];

export const EIGHT_STEP_JOURNEY: JourneyTimelineStep[] = [
  {
    step: "01",
    title: "Tell us about your business",
    summary:
      "Provide only the practical business details needed to guide setup — your business idea, industry, proposed activities, target customers, founder information, preferred location or pathway, and key operating requirements.",
    whatUserDoes:
      "Enter your business idea, industry, proposed activities, target customer geography, founder structure, preferred location/pathway, and expected visas or office needs.",
    whatPlatformDoes:
      "Validates and stores only workflow-necessary fields in a save-and-resume draft profile inside your isolated workspace.",
    aiAgentInvolved: "BizNavigator Orchestrator (Intake Coordinator)",
    outputUserReceives: "Saved initial business intake record ready for profile structuring.",
    demoLabel: "Illustrative Example — Step 1 Intake (Meridian Cloud Advisory Demo)",
    demoHighlights: [
      "Business idea & industry: B2B Cloud Software & Digital Advisory",
      "Proposed activities: Software Consultancy & Systems Integration",
      "Target customers: International B2B & GCC enterprise clients",
      "Founder info & requirements: 2 individual founders, 4 Year-1 visas, flexi-desk start",
    ],
    outcome: "Translates an open business concept into workflow-ready commercial inputs.",
    humanControl: "You control every factual input and can save or revise anytime.",
  },
  {
    step: "02",
    title: "Understand your requirements",
    summary:
      "Organizes your entrepreneur and business profile cleanly, checks completeness across key setup criteria, and flags any missing details needed before generating tailored recommendations.",
    whatUserDoes:
      "Review the structured summary of your business profile and fill in any highlighted gaps (such as UAE vs. overseas trade scope or visa count).",
    whatPlatformDoes:
      "Normalizes intake attributes, checks prerequisite completeness, and connects your business context to downstream strategy and compliance modules.",
    aiAgentInvolved: "BizNavigator Orchestrator",
    outputUserReceives:
      "Completed Business Profile with clear prerequisite checklist and readiness status.",
    demoLabel: "Illustrative Example — Structured Profile (Demo)",
    demoHighlights: [
      "Onshore UAE retail: Not planned in Year 1 (B2B regional & export focus)",
      "Shareholding structure: 60% / 40% individual ownership",
      "Identified requirement: Verify tech Free Zone vs. Mainland eligibility & VAT scope",
    ],
    outcome: "Creates one consistent profile reused across every specialist step.",
    humanControl: "Edit assumptions or save incomplete drafts before launching analysis.",
  },
  {
    step: "03",
    title: "Explore your business setup strategy",
    summary:
      "The Licensing Strategy Agent evaluates relevant setup pathways and presents a structured comparison between Dubai Mainland and Free Zone options with separated fee estimates.",
    whatUserDoes:
      "Inspect the weighted comparison across market access, ownership, office rules, visa scalability, and cost categories.",
    whatPlatformDoes:
      "Scores Dubai Mainland (DET Standard and Instant Licences) alongside relevant Free Zones (such as Dubai Internet City, DMCC, DIFC, IFZA, or CommerCity) against 11 structured criteria.",
    aiAgentInvolved: "Licensing Strategy Agent",
    outputUserReceives:
      "Illustrative-to-tailored Mainland vs. Free Zone Comparison Matrix separating authority fees from operational estimates.",
    demoLabel: "Illustrative Comparison Example — Meridian Cloud Advisory (Demo)",
    demoHighlights: [
      "Pathway A (Free Zone — Dubai Internet City): Tech cluster alignment, flexi-desk start, onshore trade requires DET permit/distributor",
      "Pathway B (Mainland — DET Standard LLC): Direct onshore UAE & government contracting, physical Ejari lease required",
      "Cost separation: Official authority licence fees shown separately from visa, lease, and service estimates",
    ],
    outcome: "Clarifies key strategic trade-offs before committing to an authority.",
    humanControl: "Test assumptions interactively before any pathway decision.",
  },
  {
    step: "04",
    title: "Research regulations",
    summary:
      "The Regulatory Research Agent retrieves current rules from official UAE government, Free Zone, tax, and ministry portals and attaches verifiable source links.",
    whatUserDoes:
      "Review cited authority requirements for your proposed business activities, tax thresholds, and sector clearances.",
    whatPlatformDoes:
      "Queries domain-whitelisted official UAE portals and cross-checks Corporate Tax, VAT (AED 375,000 mandatory threshold), UBO, and special approvals.",
    aiAgentInvolved: "Regulatory Research Agent",
    outputUserReceives:
      "Verified Regulatory Brief with direct official source links (dubaidet.gov.ae, tax.gov.ae, moec.gov.ae).",
    demoLabel: "Illustrative Example — Official Portal Citations (Demo)",
    demoHighlights: [
      "Dubai DET / DIC: Software consultancy activity eligibility verified on official authority portal",
      "FTA Corporate Tax: 0% QFZP rules require qualifying income & substance — not automatic for Free Zones",
      "FTA VAT & MoEC UBO: AED 375,000 taxable supply threshold & Cabinet Res. 109/2023 register noted",
    ],
    outcome: "Replaces hearsay with traceable primary UAE regulatory sources.",
    humanControl: "Confirm applicable rules alongside qualified UAE advisors.",
  },
  {
    step: "05",
    title: "Prepare your documents",
    summary:
      "Once you confirm your pathway, the Form Automation Agent organizes required business and founder records into structured registration drafts and flags any missing details.",
    whatUserDoes:
      "Upload supporting passport/corporate PDFs or enter shareholding details, then supply any flagged missing fields.",
    whatPlatformDoes:
      "Extracts verified fields without guessing missing identity data and compiles Trade Name, Initial Approval, UBO, and MOA preparation packs.",
    aiAgentInvolved: "Form Automation Agent",
    outputUserReceives:
      "Downloadable Registration Preparation Pack (DOCX / PDF / Markdown) plus explicit missing-field checklist.",
    demoLabel: "Illustrative Example — Registration Pack Progress (Demo)",
    demoHighlights: [
      "Compiled: 3 ranked Trade Name candidates & Initial Approval inputs",
      "Compiled: Shareholding & UBO declaration draft (Cabinet Res. 109/2023)",
      "Flagged gap: Co-founder passport expiry date missing — highlighted for user entry",
    ],
    outcome: "Prepares organized filing packs without fabricating personal data.",
    humanControl: "Verify extracted records; automated portal filing remains disabled.",
  },
  {
    step: "06",
    title: "Prepare for banking",
    summary:
      "The Banking Readiness Agent organizes typical UAE corporate banking KYC/KYB documentation, drafts your 17-section business plan and 12-month financial model, and surfaces readiness gaps.",
    whatUserDoes:
      "Confirm counterparty regions, source-of-funds explanation, and adjust Year 1 revenue, payroll, and operating assumptions.",
    whatPlatformDoes:
      "Assesses completeness across 13 typical KYB categories and 8 readiness criteria, while labeling financial planning assumptions transparently.",
    aiAgentInvolved: "Banking Readiness Agent",
    outputUserReceives:
      "KYB Readiness Report, 17-Section Business Plan (PDF), and Editable 12-Month Financial Model.",
    demoLabel: "Illustrative Example — Banking Readiness Snapshot (Demo)",
    demoHighlights: [
      "Organized: Executive narrative, source of capital & key client/supplier overview",
      "Flagged gap: Sample signed client master service agreement or contract pipeline recommended",
      "Note: Corporate banking partners are not directly connected for automated account opening; approval rests solely with each bank",
    ],
    outcome: "Helps founders approach UAE corporate bank onboarding organized.",
    humanControl: "You edit financial inputs; no unapproved bank transmission occurs.",
  },
  {
    step: "07",
    title: "Review and approve",
    summary:
      "Before consequential decisions or dossier exports, the Compliance Auditor Agent checks completeness and citations, then pauses for your explicit human approval.",
    whatUserDoes:
      "Inspect the Compliance Auditor summary, verify your jurisdiction lock (Checkpoint 1) and final pre-export pack (Checkpoint 2), and click approve or request revisions.",
    whatPlatformDoes:
      "Verifies source integrity, numerical consistency, and identifier masking across packs, logging every human approval decision cleanly.",
    aiAgentInvolved: "Compliance Auditor Agent + Human Founder Gate",
    outputUserReceives:
      "Audit-Verified Dossier Bundle unlocked for user-directed export — with automated portal submissions and payments blocked.",
    demoLabel: "Illustrative Example — Human Approval Gates (Demo)",
    demoHighlights: [
      "Checkpoint 1: Founder explicitly confirmed Dubai Internet City Free Zone pathway",
      "Audit check: All regulatory citations present & sensitive IDs masked",
      "Checkpoint 2: Awaiting explicit founder sign-off to export final filing & banking bundles",
    ],
    outcome: "Ensures consequential setup actions never happen without founder authorization.",
    humanControl:
      "Mandatory Checkpoints 1 & 2: Official portal uploads & fee payments remain strictly manual/user-controlled.",
    isCheckpoint: true,
  },
  {
    step: "08",
    title: "Track your journey",
    summary:
      "Monitor completed milestones, pending founder tasks, prepared documents, pathway recommendations, approval requests, and upcoming UAE compliance dates in one workspace dashboard.",
    whatUserDoes:
      "Track ongoing setup progress, review regulatory update alerts, and manage Corporate Tax, VAT, UBO, and renewal calendar reminders.",
    whatPlatformDoes:
      "Keeps workspace tasks, generated artifacts, compliance deadlines, and official portal change notifications synchronized across your team.",
    aiAgentInvolved: "BizNavigator Orchestrator + Compliance Monitoring",
    outputUserReceives:
      "Live Business Establishment Dashboard covering tasks, documents, approvals & post-setup compliance.",
    demoLabel: "Illustrative Example — Journey Tracking Dashboard (Demo)",
    demoHighlights: [
      "Completed: Intake profile, Pathway comparison & Checkpoint 1 confirmation",
      "Pending: Supply missing passport expiry & review Checkpoint 2 export request",
      "Next steps: Export official portal pack, finalize bank KYB file & track post-setup tax dates",
    ],
    outcome: "Maintains ongoing operational clarity from pre-launch through post-setup compliance.",
    humanControl: "You decide when to adopt regulatory alerts or trigger advisor reviews.",
  },
];

export const AI_AGENT_ARCHITECTURE: CustomerAgentProfile[] = [
  {
    id: "orchestrator",
    name: "BizNavigator Orchestrator",
    roleLabel: "Central Journey Coordinator",
    whatItDoes:
      "Coordinates the overall setup workflow from intake to readiness, routes work to the right specialist at the right moment, and enforces human approval pauses.",
    responsibilities: [
      "Coordinates sequence across all five specialist agents",
      "Maintains shared workspace context from your business profile",
      "Pauses execution at mandatory Founder Approval checkpoints",
      "Surfaces clear progress, evidence, and next-step actions",
    ],
    exampleTasks: [
      "Receive a new business intake and dispatch parallel pathway & rule analysis",
      "Wait durably at Checkpoint 1 until the founder confirms a jurisdiction",
      "Coordinate document preparation, banking readiness, and final quality audit",
    ],
    informationUsed: [
      "Your saved 9-step business profile and setup preferences",
      "Confirmed decisions from Founder Approval checkpoints",
      "Structured handoffs returned by the five specialist agents",
    ],
    outputsProduced: [
      "Coordinated workspace execution plan and live stage status",
      "Structured Checkpoint 1 and Checkpoint 2 approval prompts",
      "Unified activity record across the business establishment journey",
    ],
    howItCollaborates:
      "Assigns licensing and regulatory analysis together, pauses for your direction at Founder Approval Checkpoint 1, then coordinates document preparation, banking readiness, and Compliance Auditor verification.",
    safeguard: "Never bypasses approval checkpoints or triggers automatic payments.",
  },
  {
    id: "licensing-strategist",
    name: "Licensing Strategy Agent",
    roleLabel: "Jurisdiction & Cost Strategist",
    whatItDoes:
      "Understands business activities, evaluates setup pathways, compares relevant licensing options, and produces structured recommendations.",
    responsibilities: [
      "Understands business activities and revenue geography",
      "Evaluates Dubai Mainland and Free Zone setup pathways",
      "Compares relevant licensing options across 11 weighted criteria",
      "Produces structured recommendations with separated fee categories",
    ],
    exampleTasks: [
      "Evaluate DET Standard vs. Instant Licence against Dubai Internet City or DMCC",
      "Highlight whether serving onshore UAE clients affects jurisdiction choice",
      "Separate official authority licensing fees from estimated operating expenses",
    ],
    informationUsed: [
      "Planned business activities and customer geography (UAE local vs. international)",
      "Expected Year 1 visa headcount, premises preference, and capital range",
      "Verified licensing rules retrieved by the Regulatory Research Agent",
    ],
    outputsProduced: [
      "Side-by-side Mainland vs. Free Zone comparison matrix",
      "Structured pathway recommendation summary with clear trade-offs",
      "Itemized cost attribution (official authority fees vs. operational estimates)",
    ],
    howItCollaborates:
      "Works closely with the Regulatory Research Agent to validate activity rules, hands its comparison matrix to the Compliance Auditor Agent, and presents options to you at Founder Approval Checkpoint 1.",
    safeguard:
      "Always separates official authority fees from estimates; cannot lock a jurisdiction without your sign-off.",
  },
  {
    id: "regulatory-researcher",
    name: "Regulatory Research Agent",
    roleLabel: "Official Portal Verifier",
    whatItDoes:
      "Researches relevant official regulatory information, retrieves supporting evidence, identifies applicable requirements, and provides source references.",
    responsibilities: [
      "Researches relevant official regulatory information across UAE portals",
      "Retrieves supporting evidence from primary authority publications",
      "Identifies applicable activity, tax, VAT, UBO, and sector requirements",
      "Provides transparent source references on every regulatory finding",
    ],
    exampleTasks: [
      "Check whether a software or consulting activity requires special external clearance",
      "Verify VAT thresholds (AED 375,000 mandatory / AED 187,500 voluntary) from FTA portals",
      "Monitor official portal updates and flag changes for workspace review",
    ],
    informationUsed: [
      "Domain-whitelisted official UAE portals (DET, Invest in Dubai, Free Zones, FTA, MoEC, u.ae)",
      "Versioned regulatory reference records stored inside the platform",
      "Targeted sector and jurisdiction queries from fellow specialists",
    ],
    outputsProduced: [
      "Verified regulatory findings paired with direct official portal URLs",
      "Tax, UBO, and sector-approval applicability summaries",
      "Review-first regulatory change alerts preserving approved files",
    ],
    howItCollaborates:
      "Supplies cited regulatory evidence to the Licensing Strategy, Banking Readiness, and Compliance Auditor agents, while keeping previously approved filing packs untouched.",
    safeguard:
      "Restricted to official UAE authority domains rather than unverified third-party blogs.",
  },
  {
    id: "form-automation",
    name: "Form Automation Agent",
    roleLabel: "Registration Pack Compiler",
    whatItDoes:
      "Organizes required business information, helps prepare registration documentation, identifies missing information, and supports document preparation workflows.",
    responsibilities: [
      "Organizes required business, shareholder, and ownership information",
      "Helps prepare registration documentation for DET and Free Zone tracks",
      "Identifies missing identity or corporate information clearly",
      "Supports structured document preparation and export workflows",
    ],
    exampleTasks: [
      "Extract passport and corporate metadata from uploaded PDF or DOCX files",
      "Compile three compliant trade name candidates and Initial Approval inputs",
      "Flag an omitted passport expiry date rather than guessing missing data",
    ],
    informationUsed: [
      "Your confirmed jurisdiction and licence choice from Checkpoint 1",
      "Uploaded founder/shareholder records and saved business profile fields",
      "Authority-specific form structures (DET, DMCC, DIFC, Dubai Internet City)",
    ],
    outputsProduced: [
      "Structured registration packs (Trade Name, Initial Approval, UBO, MOA inputs)",
      "Downloadable DOCX, PDF, and Markdown preparation bundles",
      "Explicit missing-field checklist awaiting founder completion",
    ],
    howItCollaborates:
      "Begins after you approve your setup pathway at Checkpoint 1, coordinates corporate ownership inputs alongside Banking Readiness, and submits completed drafts to Compliance Auditor before Checkpoint 2.",
    safeguard:
      "Never fabricates missing KYC details and never submits forms or payments automatically.",
  },
  {
    id: "banking-readiness",
    name: "Banking Readiness Agent",
    roleLabel: "KYB & Financial Structurer",
    whatItDoes:
      "Helps organize business banking information, explains typical KYC/KYB documentation, identifies potential readiness gaps, and helps prepare banking application materials.",
    responsibilities: [
      "Helps organize corporate banking information and source-of-funds narratives",
      "Explains typical UAE KYC/KYB documentation expectations",
      "Identifies potential readiness gaps across key institutional review areas",
      "Helps prepare a structured business plan and 12-month financial model",
    ],
    exampleTasks: [
      "Evaluate completeness across 13 KYB categories and 8 readiness dimensions",
      "Draft a 17-section bank-ready business plan downloadable as a structured PDF",
      "Build an editable 12-month cash-flow and revenue model clearly separating user figures from estimates",
    ],
    informationUsed: [
      "Business model narrative, client/supplier geographies, and transaction volumes",
      "Confirmed legal structure and founder-provided financial assumptions",
      "Standard UAE corporate banking KYB documentation frameworks",
    ],
    outputsProduced: [
      "Corporate banking readiness scorecard with actionable gap items",
      "17-section structured business plan (PDF) and KYB dossier checklist",
      "Deterministic 12-month financial projections with editable assumptions",
    ],
    howItCollaborates:
      "Aligns licensed activities and ownership narratives with the Form Automation Agent, verifies rules with Regulatory Research, and undergoes Compliance Auditor review prior to Checkpoint 2.",
    safeguard:
      "Banking connectors stay in preparation mode; account approval rests solely with each bank.",
  },
  {
    id: "compliance-auditor",
    name: "Compliance Auditor Agent",
    roleLabel: "Independent Read-Only Reviewer",
    whatItDoes:
      "Reviews workflow outputs, identifies inconsistencies, checks whether required information is missing, and flags issues for human review.",
    responsibilities: [
      "Reviews workflow outputs independently across all preparation stages",
      "Identifies numerical, ownership, or activity inconsistencies across packs",
      "Checks whether required citations or mandatory fields are missing",
      "Flags unresolved issues clearly for human review before export",
    ],
    exampleTasks: [
      "Verify that every licensing fee and regulatory statement carries a valid official URL",
      "Confirm business plan descriptions align with selected trade licence activities",
      "Screen draft packs to confirm sensitive personal identifiers are masked cleanly",
    ],
    informationUsed: [
      "Draft pathway comparison matrices, registration packs, and business plans",
      "Required official portal citations and completeness checklists",
      "Identifier-protection screens covering passports, Emirates IDs, and IBANs",
    ],
    outputsProduced: [
      "Independent audit report and quality verdict prior to approval gates",
      "Actionable list of missing citations or incomplete documentation items",
      "Pre-export privacy and consistency verification summary",
    ],
    howItCollaborates:
      "Acts as an independent read-only checkpoint before both Founder Approval gates — requesting revisions from specialist agents or surfacing gaps directly to you.",
    safeguard: "Strictly read-only; cannot alter your files or suppress missing evidence.",
  },
];

export const IDEA_TO_SETUP_FLOW: AgentFlowStage[] = [
  {
    id: "idea",
    label: "Business idea",
    actor: "Founder Input",
    actionSummary:
      "You share your business concept — for example, launching a B2B software consultancy serving international and regional clients with 3 planned UAE visas.",
    evidenceOrOutput: "Initial venture goals, target market scope & headcount captured.",
  },
  {
    id: "orchestrator",
    label: "Orchestrator",
    actor: "BizNavigator Orchestrator",
    actionSummary:
      "Structures your saved business profile and dispatches pathway scoring and official regulatory lookups together.",
    evidenceOrOutput: "Coordinated task plan created inside your isolated workspace.",
  },
  {
    id: "licensing",
    label: "Licensing Strategy",
    actor: "Licensing Strategy Agent",
    actionSummary:
      "Evaluates Dubai Free Zone options (such as Dubai Internet City or DMCC) alongside Dubai Mainland (DET) across 11 criteria.",
    evidenceOrOutput: "Comparison matrix showing market access, premises options & fee breakdown.",
  },
  {
    id: "regulatory",
    label: "Regulatory Research",
    actor: "Regulatory Research Agent",
    actionSummary:
      "Verifies business activity rules, Corporate Tax (9% vs. verified QFZP rules), VAT thresholds (AED 375k), and UBO obligations.",
    evidenceOrOutput: "Official citations attached from dubaidet.gov.ae, tax.gov.ae & moec.gov.ae.",
  },
  {
    id: "audit",
    label: "Compliance Review",
    actor: "Compliance Auditor Agent",
    actionSummary:
      "Independently checks that citations are valid, recommendations align with your profile, and no unsupported claims appear.",
    evidenceOrOutput: "Read-only quality review passes all citation and completeness checks.",
  },
  {
    id: "approval",
    label: "Founder Approval",
    actor: "Human Approval Checkpoint",
    actionSummary:
      "The workflow pauses so you can inspect evidence, compare trade-offs, and explicitly approve your target setup direction.",
    evidenceOrOutput: "Audited jurisdiction decision confirmed by founder sign-off.",
    isCheckpoint: true,
  },
  {
    id: "next-steps",
    label: "Next Steps",
    actor: "Form, Banking & Compliance Prep",
    actionSummary:
      "Form Automation and Banking Readiness prepare your filing dossier, 17-section business plan, and compliance calendar for final export sign-off.",
    evidenceOrOutput: "Downloadable filing & banking bundles + post-setup compliance reminders.",
  },
];

export const ABOUT_CONTENT = {
  whyItExists:
    "Launching a company in Dubai attracts founders and operating businesses from around the world — yet the practical path from idea to operational readiness remains fragmented. Entrepreneurs regularly face conflicting advice across Mainland and Free Zone options, unclear cost breakdowns, manual paperwork, and unexpected delays during corporate bank onboarding and post-setup tax registration.",
  mission:
    "Our mission is to give international entrepreneurs, startup founders, investors, and advisors one structured, transparent platform to plan, prepare, and oversee their Dubai business establishment — grounded in official UAE sources and guided by explicit human control.",
  vision:
    "We envision a cross-border business setup experience where founders understand every regulatory trade-off clearly, prepare complete institutional-grade documentation without guesswork, and maintain continuous awareness of UAE compliance obligations as they grow.",
  philosophy: [
    {
      title: "Outcomes Over Jargon",
      detail:
        "Entrepreneurs need clarity on licensing pathways, documentation, banking readiness, and deadlines — not technical AI buzzwords or vague promises.",
    },
    {
      title: "Grounded in Authoritative Sources",
      detail:
        "Every regulatory note should trace back to official UAE authorities rather than unverified assumptions or recycled generic summaries.",
    },
    {
      title: "Human Sovereignty at Every Milestone",
      detail:
        "Software should accelerate research and organization while leaving every legal selection, filing authorization, and payment strictly in the founder's hands.",
    },
    {
      title: "Confidentiality by Design",
      detail:
        "Corporate plans and identity documents deserve strict organization isolation, sensitive-identifier protection, and transparent boundaries.",
    },
  ],
};

export const PATHWAY_PROFILES: PathwayProfile[] = [
  {
    id: "mainland-instant",
    label: "Mainland — DET Instant Licence",
    jurisdictionType: "Dubai Mainland",
    authorityName: "Dubai Department of Economy & Tourism (DET)",
    bestFor:
      "Commercial and professional activities seeking fast entry into the local Dubai market without a first-year physical Ejari lease (eligible activities only).",
    ownershipRule:
      "100% foreign ownership available across most commercial & professional activities.",
    uaeMarketAccess:
      "Direct trading across the UAE onshore market and government/enterprise tenders.",
    officeRequirement:
      "Virtual / flexi eligibility in Year 1 for qualifying activities; Ejari required on renewal.",
    considerations: [
      "Only specific DET activity groups qualify for the Instant Licence track.",
      "Activities requiring external ministry/regulator approval must use the Standard Licence path.",
      "Official registration and licence fees are paid directly on official DET / Invest in Dubai portals.",
    ],
    officialUrl: "https://www.dubaidet.gov.ae/en/licences-and-permits/business-licensing",
    officialUrlLabel: "Dubai DET Business Licensing",
  },
  {
    id: "mainland-normal",
    label: "Mainland — DET Standard Commercial / LLC",
    jurisdictionType: "Dubai Mainland",
    authorityName: "Dubai Department of Economy & Tourism (DET)",
    bestFor:
      "Scaling SMEs, retail, enterprise contractors, larger teams (7+ visas), or regulated activities requiring physical premises from day one.",
    ownershipRule:
      "100% foreign ownership permitted unless restricted strategic-impact activity applies.",
    uaeMarketAccess: "Unrestricted direct onshore UAE trading and multi-branch expansion.",
    officeRequirement: "Physical office or commercial premises registered with Ejari.",
    considerations: [
      "Supports higher visa allocations tied to office square footage.",
      "Requires drafted MOA, Initial Approval, and any applicable external regulator clearances.",
      "Corporate Tax (9% above AED 375,000 taxable profit, subject to FTA Small Business Relief eligibility).",
    ],
    officialUrl: "https://www.investindubai.gov.ae/en/business-setup/mainland-companies",
    officialUrlLabel: "Invest in Dubai — Mainland",
  },
  {
    id: "freezone-dmcc-dic",
    label: "Free Zone — DMCC / Dubai Internet City",
    jurisdictionType: "Dubai Free Zone",
    authorityName: "DMCC Authority / Dubai Development Authority (DIC)",
    bestFor:
      "International SaaS, technology startups, B2B consultancies, and regional trading hubs billing clients outside the UAE or operating inside specialized clusters.",
    ownershipRule: "100% foreign ownership with streamlined corporate shareholder onboarding.",
    uaeMarketAccess:
      "International & intra-zone B2B; onshore UAE trade generally requires a local distributor or DET permit.",
    officeRequirement: "Flexi-desk, co-working, or dedicated Free Zone office options.",
    considerations: [
      "Free Zone status does not automatically grant 0% UAE Corporate Tax — Qualifying Free Zone Person (QFZP) substance & qualifying-income rules apply.",
      "DIC focuses on technology & software ecosystems; DMCC excels in international trade & commodities.",
      "Clean alignment with corporate banking when business model and source of funds are well documented.",
    ],
    officialUrl: "https://dmcc.ae/",
    officialUrlLabel: "DMCC Official Portal",
  },
  {
    id: "freezone-difc",
    label: "Free Zone — DIFC (Common-Law Hub)",
    jurisdictionType: "Dubai Free Zone",
    authorityName: "Dubai International Financial Centre (DIFC / DFSA)",
    bestFor:
      "Fintech ventures, regulated financial firms, venture holding companies, and institutional advisory practices requiring an independent English common-law framework.",
    ownershipRule: "100% foreign ownership under DIFC Companies Law and independent DIFC Courts.",
    uaeMarketAccess:
      "Global financial services & B2B; regulated activities require DFSA authorization.",
    officeRequirement: "DIFC Innovation Hub / co-working or physical DIFC office suite.",
    considerations: [
      "Higher setup & regulatory compliance overhead compared to general Free Zones.",
      "Regulated financial/virtual-asset services require separate DFSA licensing review.",
      "Strong international institutional recognition for venture-backed cap tables and IP holding.",
    ],
    officialUrl: "https://www.difc.ae/",
    officialUrlLabel: "DIFC Official Portal",
  },
  {
    id: "freezone-ifza",
    label: "Free Zone — IFZA / Dubai CommerCity",
    jurisdictionType: "Dubai Free Zone",
    authorityName: "IFZA / Dubai CommerCity Authority",
    bestFor:
      "Lean remote-first consultancies, solo founders (0–2 visas), and e-commerce/digital brands optimizing initial capital outlay.",
    ownershipRule: "100% foreign ownership with digital incorporation documentation.",
    uaeMarketAccess:
      "International sales & e-commerce fulfillment; onshore retail requires Mainland permit/distributor.",
    officeRequirement:
      "Zero-visa or flexi-desk packages available; physical space optional until team growth.",
    considerations: [
      "CommerCity is purpose-built for MENA cross-border e-commerce logistics.",
      "Banks still apply full KYB scrutiny regardless of Free Zone entry cost — prepare clear client contracts and proof of funds.",
      "VAT registration becomes mandatory once taxable supplies exceed AED 375,000 in 12 months.",
    ],
    officialUrl: "https://u.ae/en/information-and-services/business",
    officialUrlLabel: "UAE Official Business Portal",
  },
];

export const FAQ_ITEMS: FAQItem[] = [
  {
    id: "what-it-does",
    question: "What does Dubai BizNavigator do?",
    answer:
      "Dubai BizNavigator is a guided business setup and execution platform that helps entrepreneurs evaluate Dubai Mainland and Free Zone pathways, verify official UAE regulatory requirements, organize incorporation and corporate banking documentation, and track ongoing compliance milestones in one structured workspace.",
  },
  {
    id: "who-can-use",
    question: "Who can use Dubai BizNavigator?",
    answer:
      "The platform is built for international entrepreneurs, startup founders, foreign investors, consultants, existing business owners expanding to Dubai, and small-to-medium businesses evaluating UAE market entry.",
  },
  {
    id: "how-agents-work",
    question: "How do the AI agents work together?",
    answer:
      "Rather than relying on one generic chatbot, a central orchestrator coordinates five specialized roles — covering licensing strategy, official regulatory research, document preparation, banking readiness, and independent quality review — pausing at mandatory human checkpoints for your confirmation.",
  },
  {
    id: "mainland-vs-freezone",
    question: "How does the platform help with Mainland versus Free Zone decisions?",
    answer:
      "It evaluates your customer geography (UAE local market vs. international B2B), planned business activities, expected visa quota, and office preference across 11 weighted criteria — clearly separating official authority fees from estimated operating expenses.",
  },
  {
    id: "automatic-registration",
    question: "Does the platform register companies or pay government fees automatically?",
    answer:
      "No. By design, Dubai BizNavigator pauses at explicit human approval checkpoints and blocks automated portal submissions or fee payments. It prepares structured, export-ready filing and banking packs for you to review and submit directly on official portals or with qualified advisors.",
  },
  {
    id: "bank-guarantee",
    question: "Is corporate bank account approval assured?",
    answer:
      "No. Corporate bank account opening and trade license issuance are decided solely by the respective UAE financial institutions and government authorities, with zero outcome assurances. Dubai BizNavigator helps you organize complete, consistent documentation and 12-month financial structures so you enter bank reviews prepared.",
  },
  {
    id: "data-handling",
    question: "How is my personal and business information handled?",
    answer:
      "Each organization operates inside an isolated workspace with encrypted storage, access permissions, and automatic masking of sensitive identifiers such as passport numbers, Emirates IDs, and IBANs. Customer documents are never used to train public AI models.",
  },
  {
    id: "missing-documents",
    question: "What happens if I am missing documents or shareholder details during intake?",
    answer:
      "You can save your profile progress anytime. During document preparation, missing identity or ownership fields are flagged clearly rather than guessed or fabricated.",
  },
];

export const CURRENT_VS_ROADMAP = {
  availableNow: [
    "Save-and-resume 9-step business profile and organization workspaces",
    "11-criterion Dubai Mainland (DET) vs. Free Zone weighted comparison with clear fee attribution",
    "Official UAE portal research, cited regulatory summaries, and change alerts",
    "Identity & corporate document extraction (zero guessing) plus Trade Name, UBO & MOA preparation packs",
    "13-category corporate banking KYB readiness review, 17-section business plan PDF & 12-month financial model",
    "6-domain UAE Corporate Tax, VAT, UBO, AML & compliance calendar reminders",
    "Organization-isolated workspaces, access permissions, identifier masking & mandatory human approval checkpoints",
  ],
  roadmapAndBoundaries: [
    "Direct automated government portal filing and government fee payments (blocked by design; platform prepares export-ready packs for official portal submission)",
    "Live production bank application transmission (corporate banking partner integrations for Wio Business, Mashreq NeoBiz, Emirates NBD, and FAB currently run in sandbox/preparation mode)",
    "Licensed legal representation or registered FTA tax-agent filing (the platform assists preparation; qualified UAE advisors handle formal legal/tax sign-off)",
  ],
};
