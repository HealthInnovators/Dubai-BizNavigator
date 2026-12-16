# AI runtime regression results

Recovered saved execution evidence, not a fresh rerun. Full command outputs, collection summaries, per-case outcomes, warnings and intermediate failures are retained in [the evidence archive](AI_RUNTIME_EXECUTION_EVIDENCE.md). The last completed execution per test file is counted; collection-only commands and development repeats are excluded.

| File | Collected/passed | Failed/skipped/errors/timeouts | Exit | Launcher seconds | Evidence record |
|---|---:|---|---:|---:|---:|
| tests/unit/test_evaluation_runtime.py | 25 | 0/0/0/0 | 0 | 5.953 | 42 |
| tests/unit/test_observability_runtime.py | 11 | 0/0/0/0 | 0 | 5.062 | 43 |
| tests/unit/test_observability.py | 2 | 0/0/0/0 | 0 | 4.985 | 46 |
| tests/integration/test_langfuse_evaluation_50_plus.py | 2 | 0/0/0/0 | 0 | 9.063 | 47 |
| tests/unit/test_mem0_initialization.py | 10 | 0/0/0/0 | 0 | 2.953 | 55 |
| tests/unit/test_mem0_privacy_and_tools.py | 4 | 0/0/0/0 | 0 | 3.782 | 45 |
| tests/unit/test_agents_individual.py | 5 | 0/0/0/0 | 0 | 4.718 | 26 |
| tests/unit/test_corporate_banking_engine.py | 3 | 0/0/0/0 | 0 | 1.375 | 27 |
| tests/unit/test_execution_engine.py | 1 | 0/0/0/0 | 0 | 5.875 | 28 |
| tests/unit/test_integration_framework.py | 6 | 0/0/0/0 | 0 | 4.453 | 29 |
| tests/unit/test_multi_agent_architecture.py | 6 | 0/0/0/0 | 0 | 6.079 | 48 |
| tests/unit/test_regulatory_research_and_citations.py | 5 | 0/0/0/0 | 0 | 3.797 | 31 |
| tests/unit/test_config.py | 27 | 0/0/0/0 | 0 | 1.687 | 49 |
| tests/unit/test_cors.py | 18 | 0/0/0/0 | 0 | 7.0 | 50 |
| tests/unit/test_config_security_regressions.py | 86 | 0/0/0/0 | 0 | 7.359 | 51 |

211 distinct node IDs passed: 131 security (27+18+86), 80 runtime/evaluation/memory. The seven historical timeout files contribute 28 of those 80, not 28 additional tests. Every final file execution exited 0, with no final failures, skips, errors or timeouts. Collection counts agree with completed node IDs. Tests were executed in separate processes with plugin autoload disabled and pytest_asyncio explicitly enabled. Intermediate fixture errors, guard errors and lint errors are retained and excluded from final passes.

Final saved static checks: py_compile ten Python files exit 0 / 0.250 s; Ruff check ten files exit 0 / 0.188 s; Ruff format --check ten files exit 0 / 0.141 s. Scoped mypy seven source files exit 0 / 17.672 s; full mypy app, 152 files, exit 0 / 7.625 s. Mypy predates final test-only cleanup; application changes were already checked. No dependency installation or rerun was required in recovery.

Final corrected dry run: 56 cases, exit 0 / 10.047 s, zero outbound attempts, unchanged numerical thresholds, passing sample gates. Exact metrics and flags are retained in its evidence record. Earlier corrected run: 56 cases, exit 0 / 10.750 s. These runs execute deterministic sample workflow logic, not live model quality, live legal accuracy, Langfuse delivery or measured model cost. The controlled original script's successful runs each attempted one blocked usage-reporting call; corrected runs report zero attempts.

Execution used the existing backend virtualenv, a sequential 120-second child-process budget, cleared provider credentials, disabled process telemetry, pre-import socket/DNS/UDP guards and task-specific pytest directories. The guard's Windows socketpair exception permits local event-loop setup. This is evidence of observed isolation, not a universal sandbox guarantee. Historical exit-1 and timeout causes remain unknown. Full backend suite, database-backed integration, production performance and actual memory persistence remain unverified.

## Distinct completed tests

- `tests/integration/test_langfuse_evaluation_50_plus.py::test_dataset_contains_at_least_50_expert_scenarios_and_official_sources`
- `tests/integration/test_langfuse_evaluation_50_plus.py::test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases`
- `tests/unit/test_agents_individual.py::test_banking_readiness_agent_scores_financials_and_business_plan`
- `tests/unit/test_agents_individual.py::test_compliance_auditor_approves_verified_and_rejects_unverified_claims`
- `tests/unit/test_agents_individual.py::test_form_automation_agent_extraction_mapping_and_json_validation`
- `tests/unit/test_agents_individual.py::test_licensing_strategist_activity_mapping_comparison_and_costs`
- `tests/unit/test_agents_individual.py::test_regulatory_researcher_official_domain_grounding_and_citations`
- `tests/unit/test_config.py::test_algorithm_key_size[HS256-32]`
- `tests/unit/test_config.py::test_algorithm_key_size[HS384-48]`
- `tests/unit/test_config.py::test_algorithm_key_size[HS512-64]`
- `tests/unit/test_config.py::test_cors_comma_string_parsing`
- `tests/unit/test_config.py::test_deployment_defaults[production]`
- `tests/unit/test_config.py::test_deployment_defaults[staging]`
- `tests/unit/test_config.py::test_invalid_database_credentials[-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[None-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[None-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[invalid-synthetic-marker-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[invalid-synthetic-marker-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:dbn_app_dev_secret@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:dbn_app_dev_secret@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:synthetic-marker@db.invalid:bad/app-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role:synthetic-marker@db.invalid:bad/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role@db.invalid/app?password=post%67res-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[postgresql+psycopg://role@db.invalid/app?password=post%67res-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[sqlite:///synthetic-DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_database_credentials[sqlite:///synthetic-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config.py::test_invalid_key[   ]`
- `tests/unit/test_config.py::test_invalid_key[]`
- `tests/unit/test_config.py::test_invalid_key[replace-with-32-char-random-secret]`
- `tests/unit/test_config.py::test_invalid_key[short]`
- `tests/unit/test_config.py::test_psycopg_dsn_normalization`
- `tests/unit/test_config.py::test_supported_environments`
- `tests/unit/test_config.py::test_unsupported_algorithm`
- `tests/unit/test_config_security_regressions.py::test_actual_startup_failure`
- `tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[RS256]`
- `tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[none]`
- `tests/unit/test_config_security_regressions.py::test_algorithm_allowlist[unrecognized]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS256]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS384]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[CERTIFICATE-HS512]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS256]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS384]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[PUBLIC KEY-HS512]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS256]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS384]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[RSA PRIVATE KEY-HS512]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS256]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS384]`
- `tests/unit/test_config_security_regressions.py::test_asymmetric_material_rejected[ssh-rsa-HS512]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role:synthetic%40password%3Avalue@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role:synthetic%40password%3Avalue@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@[2001:db8::1]:5432/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@[2001:db8::1]:5432/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app?passfile=/run/synthetic-passfile-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid/app?passfile=/run/synthetic-passfile-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid:5432/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_accepted_by_actual_dialect[postgresql+psycopg://role@db.invalid:5432/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+asyncpg://role@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+asyncpg://role@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role:post%67res@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role:post%67res@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role@/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql+psycopg://role@/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql://role@db.invalid/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[postgresql://role@db.invalid/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[sqlite:///app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_architecture_policy[sqlite:///app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[/-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[/-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:-1/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:-1/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:0/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:0/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:65536/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:65536/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:bad/app-DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_database_rejects_invalid[:bad/app-MIGRATION_DATABASE_URL]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS256-32]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS384-48]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[-1-HS512-64]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS256-32]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS384-48]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[0-HS512-64]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS256-32]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS384-48]`
- `tests/unit/test_config_security_regressions.py::test_hmac_boundaries[1-HS512-64]`
- `tests/unit/test_config_security_regressions.py::test_invalid_dotenv_encoding`
- `tests/unit/test_config_security_regressions.py::test_local_compatibility[development]`
- `tests/unit/test_config_security_regressions.py::test_local_compatibility[testing]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[cors-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[database-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[early-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[json-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[jwt-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[multiple-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-direct]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-factory]`
- `tests/unit/test_config_security_regressions.py::test_safe_boundaries[nested-model_validate]`
- `tests/unit/test_config_security_regressions.py::test_settings_source_failure`
- `tests/unit/test_corporate_banking_engine.py::test_banking_adapter_blocks_unapproved_and_transactions`
- `tests/unit/test_corporate_banking_engine.py::test_financial_engine_determinism_attribution_and_edits`
- `tests/unit/test_corporate_banking_engine.py::test_readiness_13_requirements_non_probability_and_17_section_pdf`
- `tests/unit/test_cors.py::test_invalid_origin[*]`
- `tests/unit/test_cors.py::test_invalid_origin[https://*.invalid]`
- `tests/unit/test_cors.py::test_invalid_origin[https://site.invalid/path]`
- `tests/unit/test_cors.py::test_invalid_origin[https://site.invalid:65536]`
- `tests/unit/test_cors.py::test_invalid_origin[https://user@site.invalid]`
- `tests/unit/test_cors.py::test_invalid_origin[null]`
- `tests/unit/test_cors.py::test_origin_credentials[https://client.invalid-True]`
- `tests/unit/test_cors.py::test_origin_credentials[https://other.invalid-False]`
- `tests/unit/test_cors.py::test_origins_from_environment[development]`
- `tests/unit/test_cors.py::test_origins_from_environment[production]`
- `tests/unit/test_cors.py::test_origins_from_environment[staging]`
- `tests/unit/test_cors.py::test_preflight[DELETE-Authorization-200]`
- `tests/unit/test_cors.py::test_preflight[GET-Authorization-200]`
- `tests/unit/test_cors.py::test_preflight[PATCH-Authorization, X-Trace-ID-200]`
- `tests/unit/test_cors.py::test_preflight[POST-Authorization, Content-Type, Accept, Last-Event-ID-200]`
- `tests/unit/test_cors.py::test_preflight[POST-X-Unlisted-400]`
- `tests/unit/test_cors.py::test_preflight[PUT-Content-Type-200]`
- `tests/unit/test_cors.py::test_preflight[TRACE-Authorization-400]`
- `tests/unit/test_evaluation_runtime.py::test_citation_scoring[False-False-https://tax.gov.ae/-False-0.0]`
- `tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://tax.gov.ae/-False-1.0]`
- `tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-False-https://untrusted.invalid/-True-0.0]`
- `tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-False-0.0]`
- `tests/unit/test_evaluation_runtime.py::test_citation_scoring[True-True-https://tax.gov.ae/-True-1.0]`
- `tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[False-1]`
- `tests/unit/test_evaluation_runtime.py::test_cli_gate_exit[True-0]`
- `tests/unit/test_evaluation_runtime.py::test_cli_invalid_dataset_exit`
- `tests/unit/test_evaluation_runtime.py::test_installed_sdk_interfaces`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_profile]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[bad_source]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[duplicate]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[empty]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_expected]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[missing_input]`
- `tests/unit/test_evaluation_runtime.py::test_invalid_dataset[object]`
- `tests/unit/test_evaluation_runtime.py::test_missing_citation_url_is_unsupported`
- `tests/unit/test_evaluation_runtime.py::test_missing_results_do_not_pass`
- `tests/unit/test_evaluation_runtime.py::test_offline_guard_restores_sockets`
- `tests/unit/test_evaluation_runtime.py::test_offline_settings_override_explicit_credentials`
- `tests/unit/test_evaluation_runtime.py::test_pii_scoring_and_determinism`
- `tests/unit/test_evaluation_runtime.py::test_real_workflow_fails_wrong_ground_truth`
- `tests/unit/test_evaluation_runtime.py::test_sync_rejected_in_dry_run`
- `tests/unit/test_evaluation_runtime.py::test_unverified_duplicate_does_not_inherit_verified_status`
- `tests/unit/test_evaluation_runtime.py::test_valid_dataset`
- `tests/unit/test_execution_engine.py::test_async_job_executes_and_streams_events`
- `tests/unit/test_integration_framework.py::test_banking_hmac_sha256_and_uuidv4_idempotency`
- `tests/unit/test_integration_framework.py::test_banking_oauth2_five_retries_circuit_breaker_and_mtls`
- `tests/unit/test_integration_framework.py::test_circuit_breaker_trips_and_blocks_repeated_failures`
- `tests/unit/test_integration_framework.py::test_rate_limiter_enforces_token_budget`
- `tests/unit/test_integration_framework.py::test_registry_registers_all_10_providers_with_honest_availability`
- `tests/unit/test_integration_framework.py::test_secrets_manager_isolates_dev_sandbox_staging_production_environments`
- `tests/unit/test_mem0_initialization.py::test_application_import_is_lazy`
- `tests/unit/test_mem0_initialization.py::test_disabled_skips_import[disabled]`
- `tests/unit/test_mem0_initialization.py::test_disabled_skips_import[local_fallback]`
- `tests/unit/test_mem0_initialization.py::test_existing_directory_cannot_be_silently_rebound`
- `tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[pgvector_oss]`
- `tests/unit/test_mem0_initialization.py::test_initialization_failure_sanitized[platform]`
- `tests/unit/test_mem0_initialization.py::test_oss_uses_supported_config`
- `tests/unit/test_mem0_initialization.py::test_platform_missing_key_does_not_select_oss`
- `tests/unit/test_mem0_initialization.py::test_supported_state_directory`
- `tests/unit/test_mem0_initialization.py::test_tenant_identifiers_remain_distinct`
- `tests/unit/test_mem0_privacy_and_tools.py::test_agent_memory_tools_rbac_and_read_only_restrictions`
- `tests/unit/test_mem0_privacy_and_tools.py::test_mem0_oss_config_builder`
- `tests/unit/test_mem0_privacy_and_tools.py::test_mem0_sensitive_data_exclusion_and_chatter_filtering`
- `tests/unit/test_mem0_privacy_and_tools.py::test_memory_classification_and_deduplication_helpers`
- `tests/unit/test_multi_agent_architecture.py::test_agent_registry_and_deep_agent_construction`
- `tests/unit/test_multi_agent_architecture.py::test_compliance_auditor_rejects_pii_and_unsupported_claims`
- `tests/unit/test_multi_agent_architecture.py::test_execution_controls_budget_timeout_circuit_breaker_and_idempotency`
- `tests/unit/test_multi_agent_architecture.py::test_handoff_validation_and_gate_1_prerequisite`
- `tests/unit/test_multi_agent_architecture.py::test_tech_startup_demo_end_to_end_sample_workflow`
- `tests/unit/test_multi_agent_architecture.py::test_vfs_path_confinement_and_auditor_read_only_permissions`
- `tests/unit/test_observability.py::test_langfuse_auth_check_and_flush`
- `tests/unit/test_observability.py::test_pii_redaction_scrubs_uae_identifiers`
- `tests/unit/test_observability_runtime.py::test_body_exception_not_swallowed_or_reyielded`
- `tests/unit/test_observability_runtime.py::test_disabled_client_never_used`
- `tests/unit/test_observability_runtime.py::test_external_failures_are_sanitized`
- `tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[observation]`
- `tests/unit/test_observability_runtime.py::test_failed_context_entry_degrades_once[propagate]`
- `tests/unit/test_observability_runtime.py::test_init_owned_shutdown_and_missing_secret`
- `tests/unit/test_observability_runtime.py::test_metadata_masking_and_trace_score_link`
- `tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[False-observation]`
- `tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[False-propagate]`
- `tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[True-observation]`
- `tests/unit/test_observability_runtime.py::test_sdk_exit_failure_does_not_replace_body_error[True-propagate]`
- `tests/unit/test_regulatory_research_and_citations.py::test_page_fetch_blocks_unofficial_urls_and_extracts_claims`
- `tests/unit/test_regulatory_research_and_citations.py::test_regulatory_change_detection_categories_and_safety_flags`
- `tests/unit/test_regulatory_research_and_citations.py::test_regulatory_tool_suite_and_compliance_auditor_citation_check`
- `tests/unit/test_regulatory_research_and_citations.py::test_source_registry_covers_initial_official_portals_and_is_extensible`
- `tests/unit/test_regulatory_research_and_citations.py::test_source_verification_excludes_unverified_and_third_party_claims`


## Steps 20C-20D final outcome

AI-RUNTIME-REVIEW-01 RESOLVED AND VERIFIED: both synchronization diagnostics now log only exception class plus operation/failure event. Original synthetic reproduction retained (4 expected failures/3 passes); final fresh distinct regression 218 passed (131 prior security + 80 prior runtime/evaluation/memory + 7 new sync security), zero final failures/skips/errors/timeouts. Syntax/Ruff/scoped and full mypy passed, full scope 152 application files. Corrected 56-case sample dry run passes all gates with zero attempts and unchanged thresholds. Intermediate blocked EC2 metadata discovery is retained separately, corrected only in the diagnostic environment. See STEP_20C_LANGFUSE_DIAGNOSTIC_SECURITY_FIX.md, STEP_20D_AI_RUNTIME_FINAL_REGRESSION.md and separate new JSONL evidence. READY WITH VERIFICATION LIMITATIONS. Historical Langfuse exit-1 cause remains unknown; historical timeout cause remains unconfirmed. Live model quality, actual Langfuse delivery, persistent Mem0 backend behavior and full backend integration remain unverified. No staging, commits, pushes or Steps 21-25.
