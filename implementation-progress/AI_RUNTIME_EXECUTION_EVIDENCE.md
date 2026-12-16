# Recovered AI runtime command evidence

Recovered from the interrupted batch; these commands were not rerun during finalization.
Original JSONL SHA-256: `f497fb740fc7710b425a60667a5c26789c3000bfe8f3a6a53b066eb19ab6b94d`. 55 records. Relative paths preserve confidentiality.

## Complete command ledger

### Record 1

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 1; launcher duration 9.672 seconds.

```text
Traceback (most recent call last):
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 45, in <module>
    runpy.run_path(target, run_name="__main__")
  File "<frozen runpy>", line 287, in run_path
  File "<frozen runpy>", line 98, in _run_module_code
  File "<frozen runpy>", line 88, in _run_code
  File "evals/run_langfuse_evals.py", line 232, in <module>
    sys.exit(main())
             ^^^^^^
  File "evals/run_langfuse_evals.py", line 213, in main
    summary = asyncio.run(
              ^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 194, in run
    with Runner(debug=debug, loop_factory=loop_factory) as runner:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 58, in __enter__
    self._lazy_init()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 137, in _lazy_init
    self._loop = events.new_event_loop()
                 ^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\events.py", line 823, in new_event_loop
    return get_event_loop_policy().new_event_loop()
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\events.py", line 720, in new_event_loop
    return self._loop_factory()
           ^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\windows_events.py", line 316, in __init__
    super().__init__(proactor)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 640, in __init__
    self._make_self_pipe()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 787, in _make_self_pipe
    self._ssock, self._csock = socket.socketpair()
                               ^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\socket.py", line 623, in _fallback_socketpair
    csock.connect((addr, port))
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 20, in connect
    return reject()
           ^^^^^^^^
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 15, in reject
    raise RuntimeError("OFFLINE_GUARD: outbound network prohibited")
RuntimeError: OFFLINE_GUARD: outbound network prohibited
OFFLINE_GUARD outbound_attempts=1
sys:1: RuntimeWarning: coroutine 'run_evaluation_suite' was never awaited
Exception ignored in: <function BaseEventLoop.__del__ at 0x000001D922AB2CA0>
Traceback (most recent call last):
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\base_events.py", line 732, in __del__
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 697, in close
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 779, in _close_self_pipe
AttributeError: 'ProactorEventLoop' object has no attribute '_ssock'
```

### Record 2

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 0; launcher duration 12.281 seconds.

```text
Unknown configuration key 'version'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'output_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'sensitive_data_protection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'external_action_authorization'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'regulatory_citation_verification'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'input_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'prompt_injection_detection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'tool_call_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
{
  "avg_licensing_accuracy": 1.0,
  "avg_citation_grounding_rate": 1.0,
  "avg_form_prefill_completeness": 1.0,
  "avg_banking_readiness_coverage": 1.0,
  "avg_compliance_coverage": 1.0,
  "avg_subagent_task_completion": 1.0,
  "avg_unsupported_citation_rate": 0.0,
  "p95_latency_seconds": 0.0974,
  "avg_estimated_cost_usd": 0.0,
  "avg_pii_masking_integrity": 1.0
}
{
  "quality_gates_passed": true,
  "gate_checks": {
    "licensing_accuracy": true,
    "form_prefill_completeness": true,
    "subagent_task_completion": true,
    "unsupported_citation_rate": true,
    "full_package_latency_p95": true,
    "llm_cost_per_package": true,
    "pii_masking_integrity": true
  }
}
OFFLINE_GUARD outbound_attempts=1
```

### Record 3

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 0; launcher duration 8.156 seconds.

```text
Unknown configuration key 'sensitive_data_protection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'version'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'external_action_authorization'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'output_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'tool_call_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'regulatory_citation_verification'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'prompt_injection_detection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'input_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\urllib\request.py", line 1344, in do_open
    h.request(req.get_method(), req.selector, req.data, headers,
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1338, in request
    self._send_request(method, url, body, headers, encode_chunked)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1384, in _send_request
    self.endheaders(body, encode_chunked=encode_chunked)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1333, in endheaders
    self._send_output(message_body, encode_chunked=encode_chunked)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1093, in _send_output
    self.send(msg)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1037, in send
    self.connect()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1472, in connect
    super().connect()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\http\client.py", line 1003, in connect
    self.sock = self._create_connection(
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 17, in reject
    traceback.print_stack(limit=9)
{
  "avg_licensing_accuracy": 1.0,
  "avg_citation_grounding_rate": 1.0,
  "avg_form_prefill_completeness": 1.0,
  "avg_banking_readiness_coverage": 1.0,
  "avg_compliance_coverage": 1.0,
  "avg_subagent_task_completion": 1.0,
  "avg_unsupported_citation_rate": 0.0,
  "p95_latency_seconds": 0.0458,
  "avg_estimated_cost_usd": 0.0,
  "avg_pii_masking_integrity": 1.0
}
{
  "quality_gates_passed": true,
  "gate_checks": {
    "licensing_accuracy": true,
    "form_prefill_completeness": true,
    "subagent_task_completion": true,
    "unsupported_citation_rate": true,
    "full_package_latency_p95": true,
    "llm_cost_per_package": true,
    "pii_masking_integrity": true
  }
}
OFFLINE_GUARD outbound_attempts=1
```

### Record 4

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 2; launcher duration 13.578 seconds.

```text
Unknown configuration key 'external_action_authorization'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'tool_call_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'input_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'output_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'prompt_injection_detection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'regulatory_citation_verification'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'version'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'sensitive_data_protection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Exception in thread Thread-1 (run):
Traceback (most recent call last):
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\threading.py", line 1075, in _bootstrap_inner
    self.run()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\threading.py", line 1012, in run
    self._target(*self._args, **self._kwargs)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 194, in run
    with Runner(debug=debug, loop_factory=loop_factory) as runner:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 58, in __enter__
    self._lazy_init()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\runners.py", line 137, in _lazy_init
    self._loop = events.new_event_loop()
                 ^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\events.py", line 823, in new_event_loop
    return get_event_loop_policy().new_event_loop()
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\events.py", line 720, in new_event_loop
    return self._loop_factory()
           ^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\windows_events.py", line 316, in __init__
    super().__init__(proactor)
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 640, in __init__
    self._make_self_pipe()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 787, in _make_self_pipe
    self._ssock, self._csock = socket.socketpair()
                               ^^^^^^^^^^^^^^^^^^^
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 26, in socketpair
    return original_socketpair(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\socket.py", line 623, in _fallback_socketpair
    csock.connect((addr, port))
  File "<repo>\apps\backend\evals\offline.py", line 45, in reject
    raise OfflineEvaluationError("External operations are prohibited during offline evaluation")
evals.offline.OfflineEvaluationError: External operations are prohibited during offline evaluation
Exception ignored in: <function BaseEventLoop.__del__ at 0x0000014224816DE0>
Traceback (most recent call last):
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\base_events.py", line 732, in __del__
    self.close()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 697, in close
    self._close_self_pipe()
  File "%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\asyncio\proactor_events.py", line 779, in _close_self_pipe
    self._ssock.close()
    ^^^^^^^^^^^
AttributeError: 'ProactorEventLoop' object has no attribute '_ssock'
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\threading.py:1077: RuntimeWarning: coroutine 'LLMRails._init_kb' was never awaited
  self._invoke_excepthook(self)
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
2026-12-15 21:41:29 [warning  ] nemo_guardrails_init_degraded  error="'LLMRails' object has no attribute '_kb'"
Unexpected external operation during offline evaluation
OFFLINE_GUARD outbound_attempts=0
```

### Record 5

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 0; launcher duration 10.75 seconds.

```text
Unknown configuration key 'input_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'tool_call_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'output_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'version'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'prompt_injection_detection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'sensitive_data_protection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'regulatory_citation_verification'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'external_action_authorization'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
{
  "dataset_size": 56,
  "execution_mode": "deterministic_sample_workflow",
  "quality_gate_scope": "offline_sample_artifacts",
  "live_model_quality_verified": false,
  "langfuse_delivery_verified": false,
  "cost_measurement": "simulated_zero"
}
{
  "avg_licensing_accuracy": 1.0,
  "avg_citation_grounding_rate": 1.0,
  "avg_form_prefill_completeness": 1.0,
  "avg_banking_readiness_coverage": 1.0,
  "avg_compliance_coverage": 1.0,
  "avg_subagent_task_completion": 1.0,
  "avg_unsupported_citation_rate": 0.0,
  "p95_latency_seconds": 0.0495,
  "avg_estimated_cost_usd": 0.0,
  "avg_pii_masking_integrity": 1.0
}
{
  "quality_gates_passed": true,
  "gate_checks": {
    "licensing_accuracy": true,
    "form_prefill_completeness": true,
    "subagent_task_completion": true,
    "unsupported_citation_rate": true,
    "full_package_latency_p95": true,
    "llm_cost_per_package": true,
    "complete_results": true,
    "pii_masking_integrity": true
  }
}
OFFLINE_GUARD outbound_attempts=0
```

### Record 6

`.tmp_offline_entry.py pytest tests/unit/test_evaluation_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5`

Exit 1; launcher duration 7.172 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 22 items

tests/unit/test_evaluation_runtime.py::test_valid_dataset PASSED         [  4%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] ERROR [  9%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] ERROR [ 13%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] ERROR [ 18%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] ERROR [ 22%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] ERROR [ 27%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] ERROR [ 31%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] ERROR [ 36%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0] PASSED [ 40%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0] PASSED [ 45%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0] PASSED [ 50%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0] PASSED [ 54%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0] PASSED [ 59%]
tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass PASSED [ 63%]
tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism PASSED [ 68%]
tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials PASSED [ 72%]
tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets PASSED [ 77%]
tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run PASSED [ 81%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0] PASSED [ 86%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1] PASSED [ 90%]
tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit ERROR [ 95%]
tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces PASSED [100%]

=================================== ERRORS ====================================
________________ ERROR at setup of test_invalid_dataset[empty] ________________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[empty]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
_______________ ERROR at setup of test_invalid_dataset[object] ________________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[object]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
______________ ERROR at setup of test_invalid_dataset[duplicate] ______________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[duplicate]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
____________ ERROR at setup of test_invalid_dataset[missing_input] ____________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[missing_input]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
__________ ERROR at setup of test_invalid_dataset[missing_expected] ___________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[missing_expected]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
_____________ ERROR at setup of test_invalid_dataset[bad_source] ______________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[bad_source]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
_____________ ERROR at setup of test_invalid_dataset[bad_profile] _____________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[bad_profile]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
_______________ ERROR at setup of test_cli_invalid_dataset_exit _______________

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_cli_invalid_dataset_exit>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^
E               PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: PermissionError
============================== warnings summary ===============================
tests/unit/test_evaluation_runtime.py::test_valid_dataset
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

.venv\Lib\site-packages\_pytest\cacheprovider.py:487
  <repo>\apps\backend\.venv\Lib\site-packages\_pytest\cacheprovider.py:487: PytestCacheWarning: cache could not write path <repo>\apps\backend\.pytest_cache\v\cache\nodeids: [Errno 13] Permission denied: '<repo>\\apps\\backend\\.pytest_cache\\v\\cache\\nodeids'
    config.cache.set("cache/nodeids", sorted(str(n) for n in self.cached_nodeids))

.venv\Lib\site-packages\_pytest\cacheprovider.py:439
  <repo>\apps\backend\.venv\Lib\site-packages\_pytest\cacheprovider.py:439: PytestCacheWarning: could not create cache path <repo>\apps\backend\.pytest_cache\v\cache\lastfailed: [WinError 5] Access is denied: '<repo>\\apps\\backend\\.pytest_cache\\v\\cache'
    config.cache.set("cache/lastfailed", current_lastfailed)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.09s call     tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces
0.01s call     tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0]
0.00s setup    tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty]
0.00s call     tests/unit/test_evaluation_runtime.py::test_valid_dataset
0.00s call     tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials
=========================== short test summary info ===========================
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
ERROR tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit - PermissionError: [WinError 5] Access is denied: '<user-home>\\AppData\\Local\\Temp\\pytest-of-jhasn'
================== 14 passed, 3 warnings, 8 errors in 5.19s ===================
OFFLINE_GUARD outbound_attempts=0
```

### Record 7

`.tmp_offline_entry.py pytest tests/unit/test_observability_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5`

Exit 0; launcher duration 5.312 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 7 items

tests/unit/test_observability_runtime.py::test_disabled_client_never_used PASSED [ 14%]
tests/unit/test_observability_runtime.py::test_body_exception_not_swallowed_or_reyielded PASSED [ 28%]
tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[propagate] PASSED [ 42%]
tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[observation] PASSED [ 57%]
tests/unit/test_observability_runtime.py::test_metadata_masking_and_trace_score_link PASSED [ 71%]
tests/unit/test_observability_runtime.py::test_init_owned_shutdown_and_missing_secret PASSED [ 85%]
tests/unit/test_observability_runtime.py::test_external_failures_are_sanitized PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_observability_runtime.py::test_disabled_client_never_used
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

.venv\Lib\site-packages\_pytest\cacheprovider.py:487
  <repo>\apps\backend\.venv\Lib\site-packages\_pytest\cacheprovider.py:487: PytestCacheWarning: could not create cache path <repo>\apps\backend\.pytest_cache\v\cache\nodeids: [WinError 5] Access is denied: '<repo>\\apps\\backend\\.pytest_cache\\v\\cache'
    config.cache.set("cache/nodeids", sorted(str(n) for n in self.cached_nodeids))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_observability_runtime.py::test_init_owned_shutdown_and_missing_secret
0.00s call     tests/unit/test_observability_runtime.py::test_disabled_client_never_used
0.00s call     tests/unit/test_observability_runtime.py::test_external_failures_are_sanitized
0.00s call     tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[observation]
0.00s call     tests/unit/test_observability_runtime.py::test_metadata_masking_and_trace_score_link
======================== 7 passed, 2 warnings in 3.50s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 8

`.tmp_offline_entry.py pytest tests/unit/test_evaluation_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 9.906 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 22 items

tests/unit/test_evaluation_runtime.py::test_valid_dataset PASSED         [  4%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] PASSED [  9%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] PASSED [ 13%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] PASSED [ 18%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] PASSED [ 22%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] PASSED [ 27%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] PASSED [ 31%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] PASSED [ 36%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0] PASSED [ 40%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0] PASSED [ 45%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0] PASSED [ 50%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0] PASSED [ 54%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0] PASSED [ 59%]
tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass PASSED [ 63%]
tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism PASSED [ 68%]
tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials PASSED [ 72%]
tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets PASSED [ 77%]
tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run PASSED [ 81%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0] PASSED [ 86%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1] PASSED [ 90%]
tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit PASSED [ 95%]
tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_evaluation_runtime.py::test_valid_dataset
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate]
0.01s call     tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces
0.01s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile]
0.01s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source]
0.01s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected]
======================== 22 passed, 1 warning in 8.05s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 9

`.tmp_offline_entry.py pytest tests/unit/test_observability.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.359 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 2 items

tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers PASSED [ 50%]
tests/unit/test_observability.py::test_langfuse_auth_check_and_flush PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s setup    tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s teardown tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s setup    tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
0.00s call     tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
======================== 2 passed, 1 warning in 3.66s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 10

`.tmp_offline_entry.py pytest tests/integration/test_langfuse_evaluation_50_plus.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 9.203 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 2 items

tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources PASSED [ 50%]
tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases PASSED [100%]

============================== warnings summary ===============================
tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
  <repo>\apps\backend\.venv\Lib\site-packages\nemoguardrails\library\jailbreak_detection\rail_config.py:77: DeprecationWarning: Use 'nim_base_url' instead. This field will be removed in a future version.
    if self.nim_url and not self.nim_base_url:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
3.75s call     tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s teardown tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s call     tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
0.00s setup    tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s setup    tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
======================== 2 passed, 2 warnings in 7.63s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 11

`.tmp_offline_entry.py pytest tests/unit/test_evaluation_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 1; launcher duration 6.187 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 23 items

tests/unit/test_evaluation_runtime.py::test_valid_dataset PASSED         [  4%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] ERROR [  8%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] ERROR [ 13%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] ERROR [ 17%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] ERROR [ 21%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] ERROR [ 26%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] ERROR [ 30%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] ERROR [ 34%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0] PASSED [ 39%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0] PASSED [ 43%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0] PASSED [ 47%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0] PASSED [ 52%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0] PASSED [ 56%]
tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass PASSED [ 60%]
tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism PASSED [ 65%]
tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials PASSED [ 69%]
tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets PASSED [ 73%]
tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run PASSED [ 78%]
tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth ERROR [ 82%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0] PASSED [ 86%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1] PASSED [ 91%]
tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit ERROR [ 95%]
tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces PASSED [100%]

=================================== ERRORS ====================================
________________ ERROR at setup of test_invalid_dataset[empty] ________________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[empty]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
_______________ ERROR at setup of test_invalid_dataset[object] ________________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[object]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
______________ ERROR at setup of test_invalid_dataset[duplicate] ______________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[duplicate]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
____________ ERROR at setup of test_invalid_dataset[missing_input] ____________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[missing_input]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
__________ ERROR at setup of test_invalid_dataset[missing_expected] ___________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[missing_expected]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
_____________ ERROR at setup of test_invalid_dataset[bad_source] ______________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[bad_source]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
_____________ ERROR at setup of test_invalid_dataset[bad_profile] _____________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_invalid_dataset[bad_profile]>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
________ ERROR at setup of test_real_workflow_fails_wrong_ground_truth ________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

self = <Coroutine test_real_workflow_fails_wrong_ground_truth>

    def setup(self) -> None:
        runner_fixture_id = f"_{self._loop_scope}_scoped_runner"
        if runner_fixture_id not in self.fixturenames:
            self.fixturenames.append(runner_fixture_id)
        # When loop factories are configured, resolve the loop factory
        # fixture early so that a factory variant change cascades cache
        # invalidation before any async fixture checks its cache.
        hook_caller = self.config.hook.pytest_asyncio_loop_factories
        if hook_caller.get_hookimpls():
            _ = self._request.getfixturevalue(_asyncio_loop_factory.__name__)
>       return super().setup()
               ^^^^^^^^^^^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:565:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
.venv\Lib\site-packages\pytest_asyncio\plugin.py:936: in pytest_fixture_setup
    return (yield)
            ^^^^^
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
_______________ ERROR at setup of test_cli_invalid_dataset_exit _______________

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
>           os.rmdir(path)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:637: PermissionError

During handling of the above exception, another exception occurred:

fixturedef = <FixtureDef argname='tmp_path' scope='function' baseid=''>
request = <SubRequest 'tmp_path' for <Function test_cli_invalid_dataset_exit>>

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(fixturedef: FixtureDef, request) -> object | None:
        if (
            fixturedef.argname == "event_loop_policy"
            and fixturedef.func.__module__ != __name__
        ):
            warnings.warn(
                PytestDeprecationWarning(_EVENT_LOOP_POLICY_FIXTURE_DEPRECATION_WARNING),
            )
        asyncio_mode = _get_asyncio_mode(request.config)
        if not _is_asyncio_fixture_function(fixturedef.func):
            if asyncio_mode == Mode.STRICT:
                # Ignore async fixtures without explicit asyncio mark in strict mode
                # This applies to pytest_trio fixtures, for example
                return (yield)
            if not _is_coroutine_or_asyncgen(fixturedef.func):
>               return (yield)
                        ^^^^^

.venv\Lib\site-packages\pytest_asyncio\plugin.py:936:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:781: in rmtree
    return _rmtree_unsafe(path, onexc)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

path = '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
onexc = functools.partial(<function on_rm_rf_error at 0x000002AEFF8936A0>, start_path=WindowsPath('//?/<repo>/apps/backend/.tmp_ai_runtime_cases'))

    def _rmtree_unsafe(path, onexc):
        def onerror(err):
            onexc(os.scandir, err.filename, err)
        results = os.walk(path, topdown=False, onerror=onerror, followlinks=os._walk_symlinks_as_files)
        for dirpath, dirnames, filenames in results:
            for name in dirnames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.rmdir(fullname)
                except OSError as err:
                    onexc(os.rmdir, fullname, err)
            for name in filenames:
                fullname = os.path.join(dirpath, name)
                try:
                    os.unlink(fullname)
                except OSError as err:
                    onexc(os.unlink, fullname, err)
        try:
            os.rmdir(path)
        except OSError as err:
>           onexc(os.rmdir, path, err)
E           PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'

%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\Lib\shutil.py:639: PermissionError
============================== warnings summary ===============================
tests/unit/test_evaluation_runtime.py::test_valid_dataset
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

.venv\Lib\site-packages\_pytest\cacheprovider.py:487
  <repo>\apps\backend\.venv\Lib\site-packages\_pytest\cacheprovider.py:487: PytestCacheWarning: could not create cache path <repo>\apps\backend\.tmp_ai_runtime_cache\v\cache\nodeids: [WinError 5] Access is denied: '<repo>\\apps\\backend\\.tmp_ai_runtime_cache\\v\\cache'
    config.cache.set("cache/nodeids", sorted(str(n) for n in self.cached_nodeids))

.venv\Lib\site-packages\_pytest\cacheprovider.py:439
  <repo>\apps\backend\.venv\Lib\site-packages\_pytest\cacheprovider.py:439: PytestCacheWarning: could not create cache path <repo>\apps\backend\.tmp_ai_runtime_cache\v\cache\lastfailed: [WinError 5] Access is denied: '<repo>\\apps\\backend\\.tmp_ai_runtime_cache\\v\\cache'
    config.cache.set("cache/lastfailed", current_lastfailed)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces
0.00s call     tests/unit/test_evaluation_runtime.py::test_valid_dataset
0.00s call     tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0]
0.00s call     tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials
0.00s call     tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets
=========================== short test summary info ===========================
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
ERROR tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit - PermissionError: [WinError 5] Access is denied: '\\\\?\\<repo>\\apps\\backend\\.tmp_ai_runtime_cases'
================== 14 passed, 3 warnings, 9 errors in 4.68s ===================
OFFLINE_GUARD outbound_attempts=0
```

### Record 12

`.tmp_offline_entry.py pytest tests/unit/test_evaluation_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.907 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 23 items

tests/unit/test_evaluation_runtime.py::test_valid_dataset PASSED         [  4%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] PASSED [  8%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] PASSED [ 13%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] PASSED [ 17%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] PASSED [ 21%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] PASSED [ 26%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] PASSED [ 30%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] PASSED [ 34%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0] PASSED [ 39%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0] PASSED [ 43%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0] PASSED [ 47%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0] PASSED [ 52%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0] PASSED [ 56%]
tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass PASSED [ 60%]
tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism PASSED [ 65%]
tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials PASSED [ 69%]
tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets PASSED [ 73%]
tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run PASSED [ 78%]
tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth PASSED [ 82%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0] PASSED [ 86%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1] PASSED [ 91%]
tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit PASSED [ 95%]
tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_evaluation_runtime.py::test_valid_dataset
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth
  <repo>\apps\backend\.venv\Lib\site-packages\nemoguardrails\library\jailbreak_detection\rail_config.py:77: DeprecationWarning: Use 'nim_base_url' instead. This field will be removed in a future version.
    if self.nim_url and not self.nim_base_url:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.39s call     tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth
0.01s call     tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces
0.01s setup    tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty]
0.01s call     tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit
0.01s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected]
======================= 23 passed, 2 warnings in 4.33s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 13

`.tmp_offline_entry.py .tmp_mem0_probe.py default`

Exit 0; launcher duration 1.031 seconds.

```text
MEM0_IMPORT default PermissionError no external client constructed
OFFLINE_GUARD outbound_attempts=0
```

### Record 14

`.tmp_offline_entry.py .tmp_mem0_probe.py writable`

Exit 0; launcher duration 9.609 seconds.

```text
MEM0_IMPORT writable success 2.2.1 AsyncMemory True AsyncMemoryClient True
OFFLINE_GUARD outbound_attempts=0
```

### Record 15

`.tmp_offline_entry.py .tmp_mem0_probe.py unwritable`

Exit 1; launcher duration 0.781 seconds.

```text
Traceback (most recent call last):
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 57, in <module>
    runpy.run_path(target, run_name="__main__")
  File "<frozen runpy>", line 287, in run_path
  File "<frozen runpy>", line 98, in _run_module_code
  File "<frozen runpy>", line 88, in _run_code
  File ".tmp_mem0_probe.py", line 17, in <module>
    import mem0
  File "<repo>\apps\backend\.venv\Lib\site-packages\mem0\__init__.py", line 5, in <module>
    from mem0.client.main import AsyncMemoryClient, MemoryClient  # noqa
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<repo>\apps\backend\.venv\Lib\site-packages\mem0\client\main.py", line 12, in <module>
    from mem0.client.project import AsyncProject, Project
  File "<repo>\apps\backend\.venv\Lib\site-packages\mem0\client\project.py", line 9, in <module>
    from mem0.memory.telemetry import capture_client_event
  File "<repo>\apps\backend\.venv\Lib\site-packages\mem0\memory\telemetry.py", line 12, in <module>
    from mem0.memory.setup import get_or_create_user_id
  File "<repo>\apps\backend\.venv\Lib\site-packages\mem0\memory\setup.py", line 12, in <module>
    os.makedirs(mem0_dir, exist_ok=True)
  File "<frozen os>", line 225, in makedirs
  File "<repo>\apps\backend\.tmp_offline_entry.py", line 45, in mkdir
    return original_mkdir(path, *args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
FileNotFoundError: [WinError 3] The system cannot find the path specified: '.tmp_ai_runtime_cases\\mem0-not-directory\\child'
OFFLINE_GUARD outbound_attempts=0
```

### Record 16

`.tmp_offline_entry.py pytest tests/unit/test_mem0_initialization.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.312 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 10 items

tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled] PASSED [ 10%]
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[local_fallback] PASSED [ 20%]
tests/unit/test_mem0_initialization.py::test_application_import_is_lazy PASSED [ 30%]
tests/unit/test_mem0_initialization.py::test_supported_state_directory PASSED [ 40%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[platform] PASSED [ 50%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss] PASSED [ 60%]
tests/unit/test_mem0_initialization.py::test_platform_missing_key_does_not_select_oss PASSED [ 70%]
tests/unit/test_mem0_initialization.py::test_oss_uses_supported_config PASSED [ 80%]
tests/unit/test_mem0_initialization.py::test_existing_directory_cannot_be_silently_rebound PASSED [ 90%]
tests/unit/test_mem0_initialization.py::test_tenant_identifiers_remain_distinct PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.02s setup    tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
0.02s call     tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
0.01s setup    tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss]
0.01s call     tests/unit/test_mem0_initialization.py::test_supported_state_directory
0.01s setup    tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[platform]
======================== 10 passed, 1 warning in 1.60s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 17

`.tmp_offline_entry.py pytest tests/unit/test_mem0_privacy_and_tools.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 9.297 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 4 items

tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering PASSED [ 25%]
tests/unit/test_mem0_privacy_and_tools.py::test_memory_classification_and_deduplication_helpers PASSED [ 50%]
tests/unit/test_mem0_privacy_and_tools.py::test_mem0_oss_config_builder PASSED [ 75%]
tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.44s call     tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions
0.00s call     tests/unit/test_mem0_privacy_and_tools.py::test_mem0_oss_config_builder
0.00s call     tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
0.00s setup    tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
0.00s teardown tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions
======================== 4 passed, 1 warning in 7.21s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 18

`.tmp_offline_entry.py .tmp_mem0_probe.py application`

Exit 0; launcher duration 3.828 seconds.

```text
MEM0_IMPORT application success 2.2.1 AsyncMemory True AsyncMemoryClient True
OFFLINE_GUARD outbound_attempts=0
```

### Record 19

`.tmp_offline_entry.py pytest tests/unit/test_observability.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 6.625 seconds.

```text
tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
tests/unit/test_observability.py::test_langfuse_auth_check_and_flush

2 tests collected in 4.82s
OFFLINE_GUARD outbound_attempts=0
```

### Record 20

`.tmp_offline_entry.py pytest tests/unit/test_agents_individual.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 4.156 seconds.

```text
tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs
tests/unit/test_agents_individual.py::test_regulatory_researcher_official_domain_grounding_and_citations
tests/unit/test_agents_individual.py::test_form_automation_agent_extraction_mapping_and_json_validation
tests/unit/test_agents_individual.py::test_banking_readiness_agent_scores_financials_and_business_plan
tests/unit/test_agents_individual.py::test_compliance_auditor_approves_verified_and_rejects_unverified_claims

5 tests collected in 2.90s
OFFLINE_GUARD outbound_attempts=0
```

### Record 21

`.tmp_offline_entry.py pytest tests/unit/test_corporate_banking_engine.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 1.015 seconds.

```text
tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits
tests/unit/test_corporate_banking_engine.py::test_readiness_13_requirements_non_probability_and_17_section_pdf
tests/unit/test_corporate_banking_engine.py::test_banking_adapter_blocks_unapproved_and_transactions

3 tests collected in 0.18s
OFFLINE_GUARD outbound_attempts=0
```

### Record 22

`.tmp_offline_entry.py pytest tests/unit/test_execution_engine.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.437 seconds.

```text
tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events

1 test collected in 3.92s
OFFLINE_GUARD outbound_attempts=0
```

### Record 23

`.tmp_offline_entry.py pytest tests/unit/test_integration_framework.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.609 seconds.

```text
tests/unit/test_integration_framework.py::test_registry_registers_all_10_providers_with_honest_availability
tests/unit/test_integration_framework.py::test_secrets_manager_isolates_dev_sandbox_staging_production_environments
tests/unit/test_integration_framework.py::test_banking_hmac_sha256_and_uuidv4_idempotency
tests/unit/test_integration_framework.py::test_banking_oauth2_five_retries_circuit_breaker_and_mtls
tests/unit/test_integration_framework.py::test_rate_limiter_enforces_token_budget
tests/unit/test_integration_framework.py::test_circuit_breaker_trips_and_blocks_repeated_failures

6 tests collected in 2.38s
OFFLINE_GUARD outbound_attempts=0
```

### Record 24

`.tmp_offline_entry.py pytest tests/unit/test_multi_agent_architecture.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.437 seconds.

```text
tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction
tests/unit/test_multi_agent_architecture.py::test_handoff_validation_and_gate_1_prerequisite
tests/unit/test_multi_agent_architecture.py::test_vfs_path_confinement_and_auditor_read_only_permissions
tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency
tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims
tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow

6 tests collected in 3.95s
OFFLINE_GUARD outbound_attempts=0
```

### Record 25

`.tmp_offline_entry.py pytest tests/unit/test_regulatory_research_and_citations.py --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.828 seconds.

```text
tests/unit/test_regulatory_research_and_citations.py::test_source_registry_covers_initial_official_portals_and_is_extensible
tests/unit/test_regulatory_research_and_citations.py::test_page_fetch_blocks_unofficial_urls_and_extracts_claims
tests/unit/test_regulatory_research_and_citations.py::test_source_verification_excludes_unverified_and_third_party_claims
tests/unit/test_regulatory_research_and_citations.py::test_regulatory_change_detection_categories_and_safety_flags
tests/unit/test_regulatory_research_and_citations.py::test_regulatory_tool_suite_and_compliance_auditor_citation_check

5 tests collected in 2.54s
OFFLINE_GUARD outbound_attempts=0
```

### Record 26

`.tmp_offline_entry.py pytest tests/unit/test_agents_individual.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 4.718 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 5 items

tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs PASSED [ 20%]
tests/unit/test_agents_individual.py::test_regulatory_researcher_official_domain_grounding_and_citations PASSED [ 40%]
tests/unit/test_agents_individual.py::test_form_automation_agent_extraction_mapping_and_json_validation PASSED [ 60%]
tests/unit/test_agents_individual.py::test_banking_readiness_agent_scores_financials_and_business_plan PASSED [ 80%]
tests/unit/test_agents_individual.py::test_compliance_auditor_approves_verified_and_rejects_unverified_claims PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs
0.00s call     tests/unit/test_agents_individual.py::test_regulatory_researcher_official_domain_grounding_and_citations
0.00s setup    tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs
0.00s call     tests/unit/test_agents_individual.py::test_banking_readiness_agent_scores_financials_and_business_plan
0.00s setup    tests/unit/test_agents_individual.py::test_banking_readiness_agent_scores_financials_and_business_plan
======================== 5 passed, 1 warning in 3.04s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 27

`.tmp_offline_entry.py pytest tests/unit/test_corporate_banking_engine.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 1.375 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 3 items

tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits PASSED [ 33%]
tests/unit/test_corporate_banking_engine.py::test_readiness_13_requirements_non_probability_and_17_section_pdf PASSED [ 66%]
tests/unit/test_corporate_banking_engine.py::test_banking_adapter_blocks_unapproved_and_transactions PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.02s call     tests/unit/test_corporate_banking_engine.py::test_readiness_13_requirements_non_probability_and_17_section_pdf
0.00s call     tests/unit/test_corporate_banking_engine.py::test_banking_adapter_blocks_unapproved_and_transactions
0.00s setup    tests/unit/test_corporate_banking_engine.py::test_banking_adapter_blocks_unapproved_and_transactions
0.00s call     tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits
0.00s setup    tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits
======================== 3 passed, 1 warning in 0.23s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 28

`.tmp_offline_entry.py pytest tests/unit/test_execution_engine.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.875 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 1 item

tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.14s call     tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events
0.01s setup    tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events
0.00s teardown tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events
======================== 1 passed, 1 warning in 4.31s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 29

`.tmp_offline_entry.py pytest tests/unit/test_integration_framework.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 4.453 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 6 items

tests/unit/test_integration_framework.py::test_registry_registers_all_10_providers_with_honest_availability PASSED [ 16%]
tests/unit/test_integration_framework.py::test_secrets_manager_isolates_dev_sandbox_staging_production_environments PASSED [ 33%]
tests/unit/test_integration_framework.py::test_banking_hmac_sha256_and_uuidv4_idempotency PASSED [ 50%]
tests/unit/test_integration_framework.py::test_banking_oauth2_five_retries_circuit_breaker_and_mtls PASSED [ 66%]
tests/unit/test_integration_framework.py::test_rate_limiter_enforces_token_budget PASSED [ 83%]
tests/unit/test_integration_framework.py::test_circuit_breaker_trips_and_blocks_repeated_failures PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_integration_framework.py::test_registry_registers_all_10_providers_with_honest_availability
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.48s call     tests/unit/test_integration_framework.py::test_registry_registers_all_10_providers_with_honest_availability
0.20s call     tests/unit/test_integration_framework.py::test_banking_oauth2_five_retries_circuit_breaker_and_mtls
0.01s setup    tests/unit/test_integration_framework.py::test_banking_oauth2_five_retries_circuit_breaker_and_mtls
0.01s call     tests/unit/test_integration_framework.py::test_circuit_breaker_trips_and_blocks_repeated_failures
0.00s call     tests/unit/test_integration_framework.py::test_secrets_manager_isolates_dev_sandbox_staging_production_environments
======================== 6 passed, 1 warning in 3.06s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 30

`.tmp_offline_entry.py pytest tests/unit/test_multi_agent_architecture.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 6.078 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 6 items

tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction PASSED [ 16%]
tests/unit/test_multi_agent_architecture.py::test_handoff_validation_and_gate_1_prerequisite PASSED [ 33%]
tests/unit/test_multi_agent_architecture.py::test_vfs_path_confinement_and_auditor_read_only_permissions PASSED [ 50%]
tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency PASSED [ 66%]
tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims PASSED [ 83%]
tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.16s call     tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow
0.14s call     tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency
0.12s call     tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction
0.01s call     tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims
0.01s setup    tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims
======================== 6 passed, 1 warning in 4.35s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 31

`.tmp_offline_entry.py pytest tests/unit/test_regulatory_research_and_citations.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.797 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 5 items

tests/unit/test_regulatory_research_and_citations.py::test_source_registry_covers_initial_official_portals_and_is_extensible PASSED [ 20%]
tests/unit/test_regulatory_research_and_citations.py::test_page_fetch_blocks_unofficial_urls_and_extracts_claims PASSED [ 40%]
tests/unit/test_regulatory_research_and_citations.py::test_source_verification_excludes_unverified_and_third_party_claims PASSED [ 60%]
tests/unit/test_regulatory_research_and_citations.py::test_regulatory_change_detection_categories_and_safety_flags PASSED [ 80%]
tests/unit/test_regulatory_research_and_citations.py::test_regulatory_tool_suite_and_compliance_auditor_citation_check PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_regulatory_research_and_citations.py::test_source_registry_covers_initial_official_portals_and_is_extensible
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_regulatory_research_and_citations.py::test_regulatory_tool_suite_and_compliance_auditor_citation_check
0.00s call     tests/unit/test_regulatory_research_and_citations.py::test_source_registry_covers_initial_official_portals_and_is_extensible
0.00s call     tests/unit/test_regulatory_research_and_citations.py::test_page_fetch_blocks_unofficial_urls_and_extracts_claims
0.00s setup    tests/unit/test_regulatory_research_and_citations.py::test_page_fetch_blocks_unofficial_urls_and_extracts_claims
0.00s setup    tests/unit/test_regulatory_research_and_citations.py::test_regulatory_tool_suite_and_compliance_auditor_citation_check
======================== 5 passed, 1 warning in 2.49s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 32

`-m ruff check app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py --fix`

Exit 1; launcher duration 0.187 seconds.

```text
C408 Unnecessary `dict()` call (rewrite as a literal)
  --> tests\unit\test_evaluation_runtime.py:92:12
   |
90 |     state = {"files": {"file.md": {"content": "passport_number: N12345678"}}}
91 |     assert eval_pii_masking_integrity(state) == 0
92 |     args = dict(case_id="synthetic", category="test", state=state, expected={"pathway": "FreeZone"}, latency_seconds=1.0)
   |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
93 |     assert evaluate_workflow_case(**args) == evaluate_workflow_case(**args)
94 |     assert PRD_QUALITY_GATES["licensing_accuracy_min"] == 0.95
   |
help: Rewrite as a literal
   |
91 |     assert eval_pii_masking_integrity(state) == 0
   -     args = dict(case_id="synthetic", category="test", state=state, expected={"pathway": "FreeZone"}, latency_seconds=1.0)
92 +     args = {"case_id": "synthetic", "category": "test", "state": state, "expected": {"pathway": "FreeZone"}, "latency_seconds": 1.0}
93 |     assert evaluate_workflow_case(**args) == evaluate_workflow_case(**args)
   |
note: This is an unsafe fix and may change runtime behavior

Found 3 errors (2 fixed, 1 remaining).
1 unsafe fix available with `--fix --unsafe-fixes`.
```

### Record 33

`-m ruff format app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.14 seconds.

```text
8 files reformatted, 2 files left unchanged
```

### Record 34

`-m py_compile app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.157 seconds.

```text

```

### Record 35

`-m ruff check app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.125 seconds.

```text
All checks passed!
```

### Record 36

`-m ruff format --check app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.156 seconds.

```text
10 files already formatted
```

### Record 37

`-m mypy app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py`

Exit 0; launcher duration 17.672 seconds.

```text
pyproject.toml: note: unused section(s): module = ['mem0.*']
Success: no issues found in 7 source files
```

### Record 38

`-m mypy app`

Exit 0; launcher duration 7.625 seconds.

```text
pyproject.toml: note: unused section(s): module = ['mem0.*']
Success: no issues found in 152 source files
```

### Record 39

`-m ruff check tests/unit/test_mem0_initialization.py`

Exit 1; launcher duration 0.141 seconds.

```text
S603 `subprocess` call: check for execution of untrusted input
  --> tests\unit\test_mem0_initialization.py:52:5
   |
50 |         "import app.memory.mem0_service; assert 'mem0' not in sys.modules"
51 |     )
52 |     subprocess.run([sys.executable, "-c", code], check=True, timeout=30, capture_output=True)
   |     ^^^^^^^^^^^^^^

Found 1 error.
```

### Record 40

`-m ruff format --check tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.11 seconds.

```text
1 file already formatted
```

### Record 41

`.tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run`

Exit 0; launcher duration 10.047 seconds.

```text
Unknown configuration key 'input_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'regulatory_citation_verification'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'output_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'external_action_authorization'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'prompt_injection_detection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'version'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'tool_call_validation'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
Unknown configuration key 'sensitive_data_protection'. This is not a built-in configuration key. Use 'custom_data' for application-specific settings.
{
  "dataset_size": 56,
  "execution_mode": "deterministic_sample_workflow",
  "quality_gate_scope": "offline_sample_artifacts",
  "live_model_quality_verified": false,
  "langfuse_delivery_verified": false,
  "cost_measurement": "simulated_zero"
}
{
  "avg_licensing_accuracy": 1.0,
  "avg_citation_grounding_rate": 1.0,
  "avg_form_prefill_completeness": 1.0,
  "avg_banking_readiness_coverage": 1.0,
  "avg_compliance_coverage": 1.0,
  "avg_subagent_task_completion": 1.0,
  "avg_unsupported_citation_rate": 0.0,
  "p95_latency_seconds": 0.0433,
  "avg_estimated_cost_usd": 0.0,
  "avg_pii_masking_integrity": 1.0
}
{
  "quality_gates_passed": true,
  "gate_checks": {
    "licensing_accuracy": true,
    "form_prefill_completeness": true,
    "subagent_task_completion": true,
    "unsupported_citation_rate": true,
    "full_package_latency_p95": true,
    "llm_cost_per_package": true,
    "complete_results": true,
    "pii_masking_integrity": true
  }
}
OFFLINE_GUARD outbound_attempts=0
```

### Record 42

`.tmp_offline_entry.py pytest tests/unit/test_evaluation_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.953 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 25 items

tests/unit/test_evaluation_runtime.py::test_valid_dataset PASSED         [  4%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty] PASSED [  8%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object] PASSED [ 12%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate] PASSED [ 16%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input] PASSED [ 20%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected] PASSED [ 24%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source] PASSED [ 28%]
tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile] PASSED [ 32%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0] PASSED [ 36%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0] PASSED [ 40%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0] PASSED [ 44%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0] PASSED [ 48%]
tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0] PASSED [ 52%]
tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass PASSED [ 56%]
tests/unit/test_evaluation_runtime.py::test_unverified_duplicate_does_not_inherit_verified_status PASSED [ 60%]
tests/unit/test_evaluation_runtime.py::test_missing_citation_url_is_unsupported PASSED [ 64%]
tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism PASSED [ 68%]
tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials PASSED [ 72%]
tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets PASSED [ 76%]
tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run PASSED [ 80%]
tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth PASSED [ 84%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0] PASSED [ 88%]
tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1] PASSED [ 92%]
tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit PASSED [ 96%]
tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_evaluation_runtime.py::test_valid_dataset
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth
  <repo>\apps\backend\.venv\Lib\site-packages\nemoguardrails\library\jailbreak_detection\rail_config.py:77: DeprecationWarning: Use 'nim_base_url' instead. This field will be removed in a future version.
    if self.nim_url and not self.nim_base_url:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.36s call     tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth
0.02s call     tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces
0.02s call     tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile]
0.01s setup    tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty]
0.01s call     tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit
======================= 25 passed, 2 warnings in 4.27s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 43

`.tmp_offline_entry.py pytest tests/unit/test_observability_runtime.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 5.062 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 11 items

tests/unit/test_observability_runtime.py::test_disabled_client_never_used PASSED [  9%]
tests/unit/test_observability_runtime.py::test_body_exception_not_swallowed_or_reyielded PASSED [ 18%]
tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[propagate] PASSED [ 27%]
tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[observation] PASSED [ 36%]
tests/unit/test_observability_runtime.py::test_metadata_masking_and_trace_score_link PASSED [ 45%]
tests/unit/test_observability_runtime.py::test_init_owned_shutdown_and_missing_secret PASSED [ 54%]
tests/unit/test_observability_runtime.py::test_external_failures_are_sanitized PASSED [ 63%]
tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[False-propagate] PASSED [ 72%]
tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[False-observation] PASSED [ 81%]
tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[True-propagate] PASSED [ 90%]
tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[True-observation] PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_observability_runtime.py::test_disabled_client_never_used
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_observability_runtime.py::test_init_owned_shutdown_and_missing_secret
0.01s call     tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[False-observation]
0.00s call     tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[propagate]
0.00s call     tests/unit/test_observability_runtime.py::test_disabled_client_never_used
0.00s call     tests/unit/test_observability_runtime.py::test_external_failures_are_sanitized
======================== 11 passed, 1 warning in 3.46s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 44

`.tmp_offline_entry.py pytest tests/unit/test_mem0_initialization.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.516 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 10 items

tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled] PASSED [ 10%]
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[local_fallback] PASSED [ 20%]
tests/unit/test_mem0_initialization.py::test_application_import_is_lazy PASSED [ 30%]
tests/unit/test_mem0_initialization.py::test_supported_state_directory PASSED [ 40%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[platform] PASSED [ 50%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss] PASSED [ 60%]
tests/unit/test_mem0_initialization.py::test_platform_missing_key_does_not_select_oss PASSED [ 70%]
tests/unit/test_mem0_initialization.py::test_oss_uses_supported_config PASSED [ 80%]
tests/unit/test_mem0_initialization.py::test_existing_directory_cannot_be_silently_rebound PASSED [ 90%]
tests/unit/test_mem0_initialization.py::test_tenant_identifiers_remain_distinct PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
1.49s call     tests/unit/test_mem0_initialization.py::test_application_import_is_lazy
0.01s setup    tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
0.01s call     tests/unit/test_mem0_initialization.py::test_supported_state_directory
0.01s setup    tests/unit/test_mem0_initialization.py::test_oss_uses_supported_config
0.01s setup    tests/unit/test_mem0_initialization.py::test_platform_missing_key_does_not_select_oss
======================== 10 passed, 1 warning in 2.49s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 45

`.tmp_offline_entry.py pytest tests/unit/test_mem0_privacy_and_tools.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 3.782 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 4 items

tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering PASSED [ 25%]
tests/unit/test_mem0_privacy_and_tools.py::test_memory_classification_and_deduplication_helpers PASSED [ 50%]
tests/unit/test_mem0_privacy_and_tools.py::test_mem0_oss_config_builder PASSED [ 75%]
tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.17s call     tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions
0.00s call     tests/unit/test_mem0_privacy_and_tools.py::test_mem0_oss_config_builder
0.00s call     tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
0.00s setup    tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering
0.00s teardown tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions
======================== 4 passed, 1 warning in 2.53s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 46

`.tmp_offline_entry.py pytest tests/unit/test_observability.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 4.985 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 2 items

tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers PASSED [ 50%]
tests/unit/test_observability.py::test_langfuse_auth_check_and_flush PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.01s call     tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s teardown tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s setup    tests/unit/test_observability.py::test_langfuse_auth_check_and_flush
0.00s setup    tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
0.00s call     tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers
======================== 2 passed, 1 warning in 3.53s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 47

`.tmp_offline_entry.py pytest tests/integration/test_langfuse_evaluation_50_plus.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 9.063 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 2 items

tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources PASSED [ 50%]
tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases PASSED [100%]

============================== warnings summary ===============================
tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
  <repo>\apps\backend\.venv\Lib\site-packages\nemoguardrails\library\jailbreak_detection\rail_config.py:77: DeprecationWarning: Use 'nim_base_url' instead. This field will be removed in a future version.
    if self.nim_url and not self.nim_base_url:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
3.70s call     tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s teardown tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s setup    tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases
0.00s call     tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
0.00s setup    tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources
======================== 2 passed, 2 warnings in 7.46s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 48

`.tmp_offline_entry.py pytest tests/unit/test_multi_agent_architecture.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 6.079 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 6 items

tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction PASSED [ 16%]
tests/unit/test_multi_agent_architecture.py::test_handoff_validation_and_gate_1_prerequisite PASSED [ 33%]
tests/unit/test_multi_agent_architecture.py::test_vfs_path_confinement_and_auditor_read_only_permissions PASSED [ 50%]
tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency PASSED [ 66%]
tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims PASSED [ 83%]
tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.14s call     tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency
0.13s call     tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow
0.12s call     tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction
0.01s call     tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims
0.00s call     tests/unit/test_multi_agent_architecture.py::test_handoff_validation_and_gate_1_prerequisite
======================== 6 passed, 1 warning in 4.60s =========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 49

`.tmp_offline_entry.py pytest tests/unit/test_config.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 1.687 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 27 items

tests/unit/test_config.py::test_supported_environments PASSED            [  3%]
tests/unit/test_config.py::test_deployment_defaults[staging] PASSED      [  7%]
tests/unit/test_config.py::test_deployment_defaults[production] PASSED   [ 11%]
tests/unit/test_config.py::test_invalid_key[] PASSED                     [ 14%]
tests/unit/test_config.py::test_invalid_key[   ] PASSED                  [ 18%]
tests/unit/test_config.py::test_invalid_key[short] PASSED                [ 22%]
tests/unit/test_config.py::test_invalid_key[replace-with-32-char-random-secret] PASSED [ 25%]
tests/unit/test_config.py::test_algorithm_key_size[HS256-32] PASSED      [ 29%]
tests/unit/test_config.py::test_algorithm_key_size[HS384-48] PASSED      [ 33%]
tests/unit/test_config.py::test_algorithm_key_size[HS512-64] PASSED      [ 37%]
tests/unit/test_config.py::test_unsupported_algorithm PASSED             [ 40%]
tests/unit/test_config.py::test_invalid_database_credentials[None-DATABASE_URL] PASSED [ 44%]
tests/unit/test_config.py::test_invalid_database_credentials[None-MIGRATION_DATABASE_URL] PASSED [ 48%]
tests/unit/test_config.py::test_invalid_database_credentials[-DATABASE_URL] PASSED [ 51%]
tests/unit/test_config.py::test_invalid_database_credentials[-MIGRATION_DATABASE_URL] PASSED [ 55%]
tests/unit/test_config.py::test_invalid_database_credentials[invalid-synthetic-marker-DATABASE_URL] PASSED [ 59%]
tests/unit/test_config.py::test_invalid_database_credentials[invalid-synthetic-marker-MIGRATION_DATABASE_URL] PASSED [ 62%]
tests/unit/test_config.py::test_invalid_database_credentials[sqlite:///synthetic-DATABASE_URL] PASSED [ 66%]
tests/unit/test_config.py::test_invalid_database_credentials[sqlite:///synthetic-MIGRATION_DATABASE_URL] PASSED [ 70%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:synthetic-marker@db.invalid:bad/app-DATABASE_URL] PASSED [ 74%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:synthetic-marker@db.invalid:bad/app-MIGRATION_DATABASE_URL] PASSED [ 77%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role@db.invalid/app?password=post%67res-DATABASE_URL] PASSED [ 81%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role@db.invalid/app?password=post%67res-MIGRATION_DATABASE_URL] PASSED [ 85%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:dbn_app_dev_secret@db.invalid/app-DATABASE_URL] PASSED [ 88%]
tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:dbn_app_dev_secret@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 92%]
tests/unit/test_config.py::test_cors_comma_string_parsing PASSED         [ 96%]
tests/unit/test_config.py::test_psycopg_dsn_normalization PASSED         [100%]

============================== warnings summary ===============================
tests/unit/test_config.py::test_supported_environments
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.34s call     tests/unit/test_config.py::test_algorithm_key_size[HS256-32]
0.01s call     tests/unit/test_config.py::test_algorithm_key_size[HS384-48]
0.01s call     tests/unit/test_config.py::test_algorithm_key_size[HS512-64]
0.01s setup    tests/unit/test_config.py::test_deployment_defaults[staging]
0.01s setup    tests/unit/test_config.py::test_invalid_database_credentials[None-MIGRATION_DATABASE_URL]
======================== 27 passed, 1 warning in 0.79s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 50

`.tmp_offline_entry.py pytest tests/unit/test_cors.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 7.0 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 18 items

tests/unit/test_cors.py::test_origin_credentials[https://client.invalid-True] PASSED [  5%]
tests/unit/test_cors.py::test_origin_credentials[https://other.invalid-False] PASSED [ 11%]
tests/unit/test_cors.py::test_preflight[GET-Authorization-200] PASSED    [ 16%]
tests/unit/test_cors.py::test_preflight[POST-Authorization, Content-Type, Accept, Last-Event-ID-200] PASSED [ 22%]
tests/unit/test_cors.py::test_preflight[PUT-Content-Type-200] PASSED     [ 27%]
tests/unit/test_cors.py::test_preflight[PATCH-Authorization, X-Trace-ID-200] PASSED [ 33%]
tests/unit/test_cors.py::test_preflight[DELETE-Authorization-200] PASSED [ 38%]
tests/unit/test_cors.py::test_preflight[TRACE-Authorization-400] PASSED  [ 44%]
tests/unit/test_cors.py::test_preflight[POST-X-Unlisted-400] PASSED      [ 50%]
tests/unit/test_cors.py::test_invalid_origin[*] PASSED                   [ 55%]
tests/unit/test_cors.py::test_invalid_origin[null] PASSED                [ 61%]
tests/unit/test_cors.py::test_invalid_origin[https://*.invalid] PASSED   [ 66%]
tests/unit/test_cors.py::test_invalid_origin[https://user@site.invalid] PASSED [ 72%]
tests/unit/test_cors.py::test_invalid_origin[https://site.invalid/path] PASSED [ 77%]
tests/unit/test_cors.py::test_invalid_origin[https://site.invalid:65536] PASSED [ 83%]
tests/unit/test_cors.py::test_origins_from_environment[development] PASSED [ 88%]
tests/unit/test_cors.py::test_origins_from_environment[staging] PASSED   [ 94%]
tests/unit/test_cors.py::test_origins_from_environment[production] PASSED [100%]

============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\telemetry\_api.py:10
  <repo>\apps\backend\.venv\Lib\site-packages\fastapi\telemetry\_api.py:10: DeprecationWarning: The opentelemetry._logs module is deprecated since version 1.46.0 and will be removed in a future release. Use opentelemetry.logs instead.
    from opentelemetry._logs import Logger, LoggerProvider, SeverityNumber

tests/unit/test_cors.py::test_origin_credentials[https://client.invalid-True]
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.11s call     tests/unit/test_cors.py::test_origin_credentials[https://client.invalid-True]
0.01s call     tests/unit/test_cors.py::test_origin_credentials[https://other.invalid-False]
0.01s call     tests/unit/test_cors.py::test_preflight[GET-Authorization-200]
0.00s call     tests/unit/test_cors.py::test_preflight[PATCH-Authorization, X-Trace-ID-200]
0.00s call     tests/unit/test_cors.py::test_origins_from_environment[staging]
======================= 18 passed, 2 warnings in 5.26s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 51

`.tmp_offline_entry.py pytest tests/unit/test_config_security_regressions.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 7.359 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 86 items

tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-direct] PASSED [  1%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-factory] PASSED [  2%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-model_validate] PASSED [  3%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-direct] PASSED [  4%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-factory] PASSED [  5%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-model_validate] PASSED [  6%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-direct] PASSED [  8%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-factory] PASSED [  9%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-model_validate] PASSED [ 10%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-direct] PASSED [ 11%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-factory] PASSED [ 12%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-model_validate] PASSED [ 13%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-direct] PASSED [ 15%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-factory] PASSED [ 16%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-model_validate] PASSED [ 17%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-direct] PASSED [ 18%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-factory] PASSED [ 19%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-model_validate] PASSED [ 20%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-direct] PASSED [ 22%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-factory] PASSED [ 23%]
tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-model_validate] PASSED [ 24%]
tests/unit/test_config_security_regressions.py::test_settings_source_failure PASSED [ 25%]
tests/unit/test_config_security_regressions.py::test_invalid_dotenv_encoding PASSED [ 26%]
tests/unit/test_config_security_regressions.py::test_actual_startup_failure PASSED [ 27%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:/app-DATABASE_URL] PASSED [ 29%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:/app-MIGRATION_DATABASE_URL] PASSED [ 30%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:bad/app-DATABASE_URL] PASSED [ 31%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:bad/app-MIGRATION_DATABASE_URL] PASSED [ 32%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:0/app-DATABASE_URL] PASSED [ 33%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:0/app-MIGRATION_DATABASE_URL] PASSED [ 34%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:-1/app-DATABASE_URL] PASSED [ 36%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:-1/app-MIGRATION_DATABASE_URL] PASSED [ 37%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:65536/app-DATABASE_URL] PASSED [ 38%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:65536/app-MIGRATION_DATABASE_URL] PASSED [ 39%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[/-DATABASE_URL] PASSED [ 40%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[/-MIGRATION_DATABASE_URL] PASSED [ 41%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[-DATABASE_URL] PASSED [ 43%]
tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[-MIGRATION_DATABASE_URL] PASSED [ 44%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app?passfile=/run/synthetic-passfile-DATABASE_URL] PASSED [ 45%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app?passfile=/run/synthetic-passfile-MIGRATION_DATABASE_URL] PASSED [ 46%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid:5432/app-DATABASE_URL] PASSED [ 47%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid:5432/app-MIGRATION_DATABASE_URL] PASSED [ 48%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app-DATABASE_URL] PASSED [ 50%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 51%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@[2001:db8::1]:5432/app-DATABASE_URL] PASSED [ 52%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@[2001:db8::1]:5432/app-MIGRATION_DATABASE_URL] PASSED [ 53%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role:synthetic%40password%3Avalue@db.invalid/app-DATABASE_URL] PASSED [ 54%]
tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role:synthetic%40password%3Avalue@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 55%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role@/app-DATABASE_URL] PASSED [ 56%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role@/app-MIGRATION_DATABASE_URL] PASSED [ 58%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://db.invalid/app-DATABASE_URL] PASSED [ 59%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 60%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql://role@db.invalid/app-DATABASE_URL] PASSED [ 61%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql://role@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 62%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+asyncpg://role@db.invalid/app-DATABASE_URL] PASSED [ 63%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+asyncpg://role@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 65%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[sqlite:///app-DATABASE_URL] PASSED [ 66%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[sqlite:///app-MIGRATION_DATABASE_URL] PASSED [ 67%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role:post%67res@db.invalid/app-DATABASE_URL] PASSED [ 68%]
tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role:post%67res@db.invalid/app-MIGRATION_DATABASE_URL] PASSED [ 69%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS256-32] PASSED [ 70%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS384-48] PASSED [ 72%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS512-64] PASSED [ 73%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS256-32] PASSED [ 74%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS384-48] PASSED [ 75%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS512-64] PASSED [ 76%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS256-32] PASSED [ 77%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS384-48] PASSED [ 79%]
tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS512-64] PASSED [ 80%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS256] PASSED [ 81%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS384] PASSED [ 82%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS512] PASSED [ 83%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS256] PASSED [ 84%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS384] PASSED [ 86%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS512] PASSED [ 87%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS256] PASSED [ 88%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS384] PASSED [ 89%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS512] PASSED [ 90%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS256] PASSED [ 91%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS384] PASSED [ 93%]
tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS512] PASSED [ 94%]
tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[none] PASSED [ 95%]
tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[RS256] PASSED [ 96%]
tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[unrecognized] PASSED [ 97%]
tests/unit/test_config_security_regressions.py::test_local_compatibility[development] PASSED [ 98%]
tests/unit/test_config_security_regressions.py::test_local_compatibility[testing] PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-direct]
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

tests/unit/test_config_security_regressions.py::test_actual_startup_failure
  <repo>\apps\backend\.venv\Lib\site-packages\fastapi\telemetry\_api.py:10: DeprecationWarning: The opentelemetry._logs module is deprecated since version 1.46.0 and will be removed in a future release. Use opentelemetry.logs instead.
    from opentelemetry._logs import Logger, LoggerProvider, SeverityNumber

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
4.40s call     tests/unit/test_config_security_regressions.py::test_actual_startup_failure
0.11s call     tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-direct]
0.03s call     tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-model_validate]
0.02s call     tests/unit/test_config_security_regressions.py::test_invalid_dotenv_encoding
0.01s setup    tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-direct]
======================= 86 passed, 2 warnings in 5.62s ========================
OFFLINE_GUARD outbound_attempts=0
```

### Record 52

`-m py_compile app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.25 seconds.

```text

```

### Record 53

`-m ruff check app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.188 seconds.

```text
All checks passed!
```

### Record 54

`-m ruff format --check app/agents/orchestrator.py app/memory/mem0_service.py app/observability/langfuse_client.py evals/dataset.py evals/offline.py evals/evaluators.py evals/run_langfuse_evals.py tests/unit/test_evaluation_runtime.py tests/unit/test_observability_runtime.py tests/unit/test_mem0_initialization.py`

Exit 0; launcher duration 0.141 seconds.

```text
10 files already formatted
```

### Record 55

`.tmp_offline_entry.py pytest tests/unit/test_mem0_initialization.py -vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Exit 0; launcher duration 2.953 seconds.

```text
============================= test session starts =============================
platform win32 -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- <repo>\apps\backend\.venv\Scripts\python.exe
cachedir: .tmp_ai_runtime_cache
rootdir: <repo>\apps\backend
configfile: pyproject.toml
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 10 items

tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled] PASSED [ 10%]
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[local_fallback] PASSED [ 20%]
tests/unit/test_mem0_initialization.py::test_application_import_is_lazy PASSED [ 30%]
tests/unit/test_mem0_initialization.py::test_supported_state_directory PASSED [ 40%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[platform] PASSED [ 50%]
tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss] PASSED [ 60%]
tests/unit/test_mem0_initialization.py::test_platform_missing_key_does_not_select_oss PASSED [ 70%]
tests/unit/test_mem0_initialization.py::test_oss_uses_supported_config PASSED [ 80%]
tests/unit/test_mem0_initialization.py::test_existing_directory_cannot_be_silently_rebound PASSED [ 90%]
tests/unit/test_mem0_initialization.py::test_tenant_identifiers_remain_distinct PASSED [100%]

============================== warnings summary ===============================
tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
  <repo>\apps\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:926: PytestDeprecationWarning: Overriding the "event_loop_policy" fixture is deprecated and will be removed in a future version of pytest-asyncio. Use the "pytest_asyncio_loop_factories" hook to customize event loop creation.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
============================= slowest 5 durations =============================
0.06s setup    tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]
0.01s call     tests/unit/test_mem0_initialization.py::test_supported_state_directory
0.01s setup    tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss]
0.01s call     tests/unit/test_mem0_initialization.py::test_existing_directory_cannot_be_silently_rebound
0.00s setup    tests/unit/test_mem0_initialization.py::test_disabled_skips_import[local_fallback]
======================== 10 passed, 1 warning in 1.39s ========================
OFFLINE_GUARD outbound_attempts=0
```

Recovery redaction: account-specific forward-slash workspace paths in historical fixture tracebacks replaced with <repo>; original JSONL hash identifies the pre-redaction evidence.
