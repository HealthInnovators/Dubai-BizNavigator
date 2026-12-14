# Requirements Conflicts

| Conflict Area | Source A | Source B | Nature of Conflict |
|---|---|---|---|
| **Geographic Scope** | BRD §5 Out-of-Scope: "Incorporation processing outside the Emirate of Dubai (Abu Dhabi, Sharjah...)" | SRD §6.3 `include_domains` includes `"adgm.com"` (Abu Dhabi Global Market) | Scope contradiction between Dubai-only V1 and ADGM domain inclusion. |
| **Langfuse Hosting** | BRD BR-5: "hosted in a UAE-compliant VPC environment" | PRD §6 / SRD §9.2: allows `https://cloud.langfuse.com` for Dev/Staging | Deployment residency ambiguity for Championship Demo vs Production. |
| **Streaming Latency** | PRD §7: "real-time progress feedback within `< 1 second`" | SRD §8: "Streaming token delivery begins within `<= 2 seconds`" | Conflicting quantitative SLA targets. |
| **Encryption at Rest** | PRD §7: "database fields encrypted at rest using AES-256" | SRD §7.1: "Database volumes and S3 storage buckets are encrypted using AES-256" | Application-level field encryption vs infrastructure volume-level encryption. |
| **API Endpoints** | SRD §6.1: `/v1/sessions/*` (`INT-01`–`INT-04`) | `ADR-001` & `api/v1/router.py`: `/api/v1/workflows`, `/api/v1/stream`, `/api/v1/workspaces` | Legacy prototype routes vs implemented Modular Monolith routes. |
| **Package Manager** | SRD §9.1: `poetry` (`poetry.lock`) | `ADR-008` & `pyproject.toml`: `uv` (`uv.lock`) | Tooling specification conflict. |
