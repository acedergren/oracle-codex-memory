# Data Model

The OCM companion schema uses the configurable `OCM_TABLE_PREFIX`, default
`OCM_`. The Oracle Agent Memory table prefix is separate and defaults to
`OAM_`.

## Tables

- `OCM_WORKSPACE`: known workspaces and canonical paths.
- `OCM_SESSION`: coding sessions scoped to workspace, user, agent, and thread.
- `OCM_MEMORY_CAPTURE`: curated writes and soft `AGENT_MEMORY_ID` references.
- `OCM_SOURCE_REF`: optional source links or checksums for captures.
- `OCM_TOOL_OUTPUT_REF`: compact redacted command/tool output references.
- `OCM_SEED_PACK`: registered seed packs.
- `OCM_SEED_RUN`: checksum-based idempotent seed executions.
- `OCM_AUDIT_EVENT`: append-only control-plane events.

## Indexes

- `OCM_MEMORY_CAPTURE_SCOPE_IDX`: `USER_ID`, `AGENT_ID`, `THREAD_ID`, `KIND`.
- `OCM_TOOL_OUTPUT_THREAD_IDX`: `THREAD_ID`, `CREATED_AT`.
- `OCM_AUDIT_SCOPE_IDX`: `USER_ID`, `AGENT_ID`, `THREAD_ID`, `EVENT_TYPE`.

## Migration Policy

- Bootstrap and admin commands may use `CREATE_IF_EMPTY` or
  `CREATE_IF_NECESSARY`.
- Normal runtime uses `REQUIRE_EXISTING`.
- `RECREATE` is reserved for dev/test reset commands.
- Migrations must be reversible and must not create foreign keys to Oracle Agent
  Memory managed tables.
