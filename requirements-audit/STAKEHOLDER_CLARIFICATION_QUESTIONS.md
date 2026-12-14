# Stakeholder Clarification Questions

1. **Geographic Scope**: Should `adgm.com` (Abu Dhabi Global Market) be removed from `OFFICIAL_UAE_DOMAINS` to match BRD §5's Dubai-only V1 scope, or is ADGM intentionally included?
2. **Langfuse Data Residency**: For the Championship Demo (Staging), is `cloud.langfuse.com` acceptable, or is a UAE-hosted VPC instance mandatory?
3. **Streaming Latency SLA**: Should the official target for first SSE token delivery be `< 1 second` (PRD §7) or `<= 2 seconds` (SRD §8)?
4. **Encryption at Rest**: Is infrastructure-level AES-256 volume/bucket encryption (SRD §7.1) sufficient, or is application-level column/field encryption (PRD §7) required for PII/KYC fields?
5. **Email & Worker Infrastructure**: Which SMTP/transactional email provider should replace the logging-only adapter in `app/integrations/email.py`, and will `AgentExecutionEngine` job state be moved to Redis/PostgreSQL for multi-replica scaling?
