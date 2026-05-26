# TDD Plan

The implementation follows red-green-refactor.

## First Slice

1. Write failing tests for config, fixed scope, redaction, seed pack
   idempotency, migration SQL, MCP handler contracts, and CLI command discovery.
2. Implement the minimal package surface to pass those tests.
3. Keep Oracle integration behind lazy adapters and integration-test gates.
4. Commit the green core before adding broad docs or packaging polish.

## Next Slices

- Add real Oracle companion repository adapter tests behind `OCM_INTEGRATION=1`.
- Add contract tests that exercise FastMCP directly once the MCP dependency is
  installed in the test environment.
- Add migration apply/drop integration tests against local Oracle AI Database
  Free Lite.
- Add ADB wallet smoke tests for the remote deployment profile.
- Add security tests for deletion credentials and raw-log opt-in behavior.

## Review Sequence

1. Spec review: confirm all public tools, CLI commands, environment variables,
   schema rules, and docs match the architecture.
2. Security review: check scope enforcement, raw-log controls, secret redaction,
   and deletion semantics.
3. Adapter review: check Oracle SDK calls against the current
   `oracleagentmemory` API before enabling integration tests.
