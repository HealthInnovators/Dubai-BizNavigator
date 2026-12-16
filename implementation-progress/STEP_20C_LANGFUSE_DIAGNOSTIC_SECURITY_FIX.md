# Step 20C Langfuse diagnostic security fix

## Finding and reproduction

AI-RUNTIME-REVIEW-01, originally recorded in the preserved Step 20B review, affects `_evaluate_cases` in `apps/backend/evals/run_langfuse_evals.py`: `langfuse_dataset_create_skipped` and `langfuse_dataset_item_sync_failed` logged `error=str(exc)`. No helper mediates these two synchronous SDK calls. The original code was executed with SDK-boundary fakes through the actual application logging configuration: 7 collected, 4 expected security failures and 3 compatibility passes, exit 1, 11.187 seconds, zero outbound attempts. Both operations leaked unique synthetic API credential, authorization, response/dataset and personal-information markers in JSON and console output. This demonstrates a diagnostic vulnerability, not actual credential disclosure. Full synthetic reproduction output is new evidence record 1; old evidence remains unchanged.

## Root cause and correction

Arbitrary external exception strings bypassed the service-level exception-class-only convention. The global regex scrubber handles selected patterns, not arbitrary payloads or personal information. Both warnings now use `error=type(exc).__name__`, matching the existing observability service convention. The event names safely identify operation/failure and the error field supplies classification. No raw message, repr, exception object, args, response body, authorization headers, request payload, traceback or exception chain is attached. Neither warning uses exc_info or logger.exception. Existing processors do not infer the active exception without such attachment. No new logger framework, global monkeypatch or arbitrary-body redaction was introduced.

## Tests and compatibility

`tests/unit/test_langfuse_sync_security.py` adds 7 parametrized cases: both error paths under JSON and console rendering (4), plus success, disabled and degraded behavior (3). Tests configure real application processors, capture rendered messages and LogRecord dictionaries, reject all synthetic markers including a nested cause, assert no exc_info/exc_text, retain operation and safe RuntimeError classification, and verify call counts. Workflow construction is faked to stop immediately after synchronization with a propagated sentinel business exception; synchronization and logging logic are real. Socket/DNS guards report zero attempts. Tests restore structlog configuration and monkeypatched bindings.

Successful creation still submits both items. Dataset-create failure still warns then attempts items; item failure still warns then breaks at the first failure. No return-value, retry, settings, dataset schema, threshold, disabled/degraded behavior or evaluation gate semantics changed. These warnings accurately identify failed operations; evaluation gate success does not assert delivery success. No new synchronization success result was introduced. Caller/workflow exceptions remain propagated.

## Adjacent paths and installed SDK boundary

The runner's adjacent exception handlers contain no other raw SDK exception warning. Dataset loading errors are input-free; CLI prints only safe schema/offline errors. Installed Langfuse 5.3.0 `create_dataset`/`create_dataset_item` delegate API errors to `handle_fern_exception` and rethrow. That third-party helper emits a raw exception at DEBUG and a fixed status-based message at ERROR. The installed logger defaults to WARNING. Enabling SDK debug logging is outside this application sanitization guarantee and can expose SDK details; no package was modified and no universal SDK-log sanitization is claimed. No additional material blocker in the corrected application paths was established.

Final status: RESOLVED AND VERIFIED within the application logging boundary. Step 20B remains historical. Historical Langfuse exit-1 cause remains unknown; historical timeout cause remains unconfirmed. Live model quality, actual Langfuse delivery, persistent Mem0 backend behavior and full backend integration remain unverified.
