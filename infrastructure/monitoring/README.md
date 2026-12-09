# Infrastructure Monitoring & Observability Baseline

- Telemetry Provider: **Langfuse SDK v5+** (replacing default LangChain/LangSmith OTLP exporters)
- Forced Env Flags: `LANGSMITH_TRACING=false`, `LANGSMITH_OTEL_ENABLED=false`
- Production Hosting Target: UAE Region VPC (`https://langfuse.internal.uae.vpc`)
- PII Redaction: Emirates IDs, IBANs, labeled passports, and secrets scrubbed prior to span export
