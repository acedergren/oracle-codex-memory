# Local V1 Acceptance Test Plan

## Source And Scope

This acceptance plan validates Local V1 for `oracle-codex-memory`: a
Python-first Codex plugin whose FastMCP sidecar can run against Oracle AI
Database Free / `FREEPDB1`, apply the `OCM_` companion schema, use
`oracleagentmemory==26.4.0` for curated memory writes and recall, seed the
default pack idempotently, and keep normal runtime on
`SchemaPolicy.REQUIRE_EXISTING`.

Repository note: no file named `plan.md` is present in this checkout. This plan
maps the approved Local V1 implementation plan and the current
`docs/development/tdd-plan.md`.

Local V1 excludes ADB production hardening, remote wallet automation, and
non-tool FastMCP resources or prompts.

## Acceptance Criteria

| ID | Criterion | Automated Evidence | Expected Result |
| --- | --- | --- | --- |
| AC-01 | Oracle Agent Memory adapter constructs the 26.4 runtime with configured pool, embedder, LLM, schema policy, table prefix, and `extract_memories=False`. | `tests/test_oracle_agent_memory_adapter.py` | Constructor and method calls match the installed SDK contract. |
| AC-02 | Curated writes, recall, similar-error lookup, and deletion always use server-side `user_id`, `agent_id=codex`, and `thread_id` scope. | `tests/test_oracle_agent_memory_adapter.py`, `tests/test_config_scope_redaction.py` | Caller payloads cannot override configured scope. |
| AC-03 | Oracle companion state is stored in `OCM_*` tables with JSON metadata and soft references to Agent Memory ids only. | `tests/test_oracle_companion_repository.py` | Captures, tool-output refs, seed runs, audits, and sessions serialize and round trip consistently. |
| AC-04 | Migrations are executable and guarded by runtime mode and schema policy. | `tests/test_migrations_mcp_cli.py` | Admin migrations work, runtime refuses unsafe policies, and destructive reset is dev-only with `RECREATE`. |
| AC-05 | Runtime backend selection is deterministic and health output is useful without leaking secrets. | `tests/test_registry_backend.py` | Oracle is selected when DB env exists, in-memory otherwise, and health reports backend, scope, schema, and redaction settings. |
| AC-06 | Public FastMCP tool names and JSON contracts remain stable and malformed input returns clear sanitized errors. | `tests/test_mcp_fastmcp_contract.py`, `tests/test_migrations_mcp_cli.py` | Tool contracts validate payloads without stack traces or secret leakage. |
| AC-07 | Seed packs are checksum-idempotent and default writes are curated. | `tests/test_seed_and_use_cases.py` | Re-running a seed pack does not duplicate successful seed records. |
| AC-08 | Command-result capture stores compact redacted references by default, and raw output is opt-in only. | `tests/test_config_scope_redaction.py`, `tests/test_seed_and_use_cases.py` | Secrets are redacted and raw logs are rejected unless explicitly enabled. |
| AC-09 | Local developer automation is present and syntactically valid. | `tests/test_developer_assets.py`, `bash -n scripts/local-oracle-free.sh` | `.env.example`, SQL bootstrap, and local container helper are usable. |
| AC-10 | The Codex plugin bundle validates. | Plugin validator script | `.codex-plugin/plugin.json`, `.mcp.json`, skill files, docs, and seed packs pass validation. |
| AC-11 | Local Oracle Free integration is available but opt-in. | `tests/integration/test_local_oracle_runtime.py` | Tests are skipped unless `OCM_INTEGRATION=1` and required Oracle/model env vars are supplied. |

## Required Test Commands

Run these for every Local V1 acceptance pass:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest tests
.venv/bin/python -m pytest tests
mkdir -p /private/tmp/ocm-pycache
PYTHONPYCACHEPREFIX=/private/tmp/ocm-pycache python3 -m compileall -q src
.venv/bin/python /Users/acedergr/.codex/skills/.system/plugin-creator/scripts/validate_plugin.py /Users/acedergr/Documents/codex-oracle-agentmemory
bash -n scripts/local-oracle-free.sh
```

The first pytest command proves the lightweight repository suite without
ambient pytest plugins. The second command proves the installed development
environment with FastMCP and Oracle dependencies available. If a developer's
bare `python3` already has the dev dependencies installed, it can replace
`.venv/bin/python`; this checkout uses the repo venv because the host Xcode
Python does not include pytest or the plugin validator's `yaml` dependency.
`PYTHONPYCACHEPREFIX` keeps compile bytecode out of restricted Apple cache
paths.

## Latest Local Verification

Verified on May 27, 2026 from
`/Users/acedergr/Documents/codex-oracle-agentmemory`:

| Command | Result |
| --- | --- |
| `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest tests` | Passed: 44 passed, 1 skipped. |
| `.venv/bin/python -m pytest tests` | Passed: 44 passed, 1 skipped. |
| `PYTHONPYCACHEPREFIX=/private/tmp/ocm-pycache python3 -m compileall -q src` | Passed. |
| `.venv/bin/python /Users/acedergr/.codex/skills/.system/plugin-creator/scripts/validate_plugin.py /Users/acedergr/Documents/codex-oracle-agentmemory` | Passed. |
| `bash -n scripts/local-oracle-free.sh` | Passed. |

The skipped pytest item is the documented `OCM_INTEGRATION=1` Oracle Free
integration gate.

## Optional Oracle Free Integration Pass

Run this pass when Oracle AI Database Free is running locally and credentials
are available:

```bash
export ORACLE_PWD='CHANGE_ME_ORACLE_SYS_PASSWORD'
scripts/local-oracle-free.sh start
sqlplus system/"$ORACLE_PWD"@localhost:1521/FREEPDB1 @scripts/create-local-user.sql

export OCM_BACKEND='oracle'
export OCM_DB_USER='ocm'
export OCM_DB_PASSWORD='<app-user-password>'
export OCM_DB_DSN='localhost:1521/FREEPDB1'
export OCM_USER_ID="$USER"
export OCM_AGENT_ID='codex'
export OCM_RUNTIME_MODE='admin'
export OCM_SCHEMA_POLICY='CREATE_IF_NECESSARY'
oracle-codex-memory init-db --apply
oracle-codex-memory migrate

export OCM_RUNTIME_MODE='runtime'
export OCM_SCHEMA_POLICY='REQUIRE_EXISTING'
OCM_INTEGRATION=1 .venv/bin/python -m pytest tests/integration
```

The integration pass accepts only if migrate, health, remember-decision, recall,
command-result capture, seed idempotency, list, and delete complete against
`FREEPDB1`.

## Manual Smoke Checklist

1. `oracle-codex-memory health` reports `backend=oracle`, configured user scope,
   companion schema status, Agent Memory schema status, and redaction settings
   without echoing passwords or API keys.
2. `oracle-codex-memory seed assets/seed-packs/oracle-codex-memory-defaults.jsonl --thread-id local-v1`
   can be run twice with idempotent results.
3. The MCP sidecar starts from `.mcp.json` and exposes the Local V1 public tool
   list without renamed tools.
4. A curated `remember_decision` write can be recalled in the same configured
   user, agent, and thread scope.
5. `delete_memory_capture` deletes the companion capture record, calls Agent
   Memory deletion when a soft reference exists, and records an audit event.

## Acceptance Decision

Local V1 is accepted when all required test commands pass, the optional
integration pass succeeds in an Oracle Free environment, and any skipped tests
are only documented environment gates such as missing FastMCP or
`OCM_INTEGRATION` not being enabled.
