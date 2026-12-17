# Step 25D durable dispatch and recovery architecture

Verified clean dev 43f61cc32f16338fe5305d657760d39ed9598e3c, parent fe5f271c84e403bcc5fc4bc84249f4f08a248a92, main 184a9c620d86e4728a06d1975aa96d6a49e4db68, empty index. Historical 72 records/288 backend/7 frontend passes are preserved, not current test executions. Read prior Steps 21-25B, architecture, evidence and issue classifications; read parent BRD/PRD/SRD read-only and ADR-001/003/006. No parent documents were copied or changed.

SRD requires durable PostgreSQL threads, explicit dual HITL, tenant isolation, outbound idempotency, SSE and restart recovery; performance/recovery targets remain unverified. Existing agent-worker deployment runs readiness ticks, not a dispatcher. This batch adds an opt-in task without editing the deployment command or starting workers. No Redis workflow dispatcher exists; no broker is introduced.

## Selected safe scope

The foundation runner reads only workflow_type and tenant/session identifiers; arbitrary request payload is irrelevant. Its effects are owned job status/event transactions. A never-claimed queued diagnostic can therefore be dispatched from existing authorized workspace/AgentSession references, without persisting raw prompts or credentials. A company-setup runner requires the original StartupProfileInput and actor/intake choices; mutable normalized workspace rows are not an immutable substitute. No sensitive intake snapshot or new schema is authorized/needed for the safe portion. Queued company-setup redispatch remains blocked on an approved durable-input design.

Use tenant-bound PostgreSQL discovery with FOR UPDATE SKIP LOCKED, bounded candidates, current actor membership/RBAC/workspace checks and the existing claim guard. Worker tenant scope is an explicit operator-supplied UUID; no global discovery, RLS bypass, new role, grant or SECURITY DEFINER function. One serial execution per worker, bounded polling/backoff and existing leases. API and worker may race for the same queued diagnostic but must use the same conditional claim; the loser never invokes its runner. Lease expiry never authorizes takeover.

Global dispatcher alternatives require a separately approved tenant-discovery capability. Celery/new brokers and unrestricted system_session scans are rejected here. Existing deployment is unchanged; the new task must be explicitly selected/configured. Live SQL locking/RLS and process restart are not proven by offline tests.

## Failure windows

| Window | Action | Safety basis/remaining risk |
|---|---|---|
| Creation committed before local task | Dispatch never-claimed diagnostic only | Persisted identifiers suffice; setup intake does not |
| Process dies before queued claim | Same restricted dispatch | Revalidate references/permissions; no status/event/checkpoint history |
| Claim commits before execution | Human review | No durable proof whether execution started; never reset running automatically |
| Execution before first checkpoint | Human review | Missing checkpoint is not proof of no effects |
| Graph checkpoint before job update | Read-only reconciliation assessment | Do not overwrite newer graph state or infer stopped owner |
| Job status versus event persistence | Existing single SQL transaction | Real transaction/locking verification still pending |
| Death while awaiting approval | Explicit current gate/checkpoint continuation | Requires authorized human and durable saver; no auto approval |
| Death after approval claim | Human review | Consumed decision or effects may be uncertain |
| Death during external action | Reconcile with external system | Remote idempotency guarantees not established |
| Ownership lost while still executing | Reject metadata/events and cancel runner on heartbeat failure | Cannot fence SDK checkpoint writes or in-flight external effects |
| Cancellation from another process | Persistent request/owner acknowledgement | Do not claim an absent worker acknowledged |
| Database failure during execution | Stop/retain review state | Graph and job transactions are separate |
| Restart while other worker active | Skip running/owned jobs | No blanket startup rewrite or takeover |

## External effects

Inspected setup_graph finalization, integrations/framework/base/storage/connectors, tools and memory calls. Setup finalization currently updates VFS/approval artifacts and checkpoints rather than proving a government/bank submission. Guarded banking/portal integrations and optional research/storage/memory/notification paths exist. IdempotencyRegistry and integration result caches are process-local; HTTP keys help within a request/retry contract, not proof of durable remote deduplication across restart. S3 writes and Mem0/SQL memory extraction are separate transactions; research is externally observable. No effects were invoked in verification. No exactly-once execution or universal replay safety is claimed.

Native checkpoint tables use SDK thread/checkpoint namespaces rather than tenant_id columns. Their pool lacks a verified tenant transaction context. Application ownership checks remain necessary; speculative SDK RLS policies are not introduced. Production startup will fail closed if the durable checkpointer is unavailable; development/testing retain explicit degraded behavior.
