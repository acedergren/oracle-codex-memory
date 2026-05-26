# Memory Model

## Agent Memory Scope

All tools construct scope on the server:

- `user_id`: configured by `OCM_USER_ID`.
- `agent_id`: configured by `OCM_AGENT_ID`, default `codex`.
- `thread_id`: the active workspace/session identifier supplied to the tool.

Caller-supplied `user_id` values are ignored. This prevents a prompt or tool
caller from broadening recall into another developer, agent, or tenant scope.

## Curated Record Types

The v1 taxonomy is intentionally lean:

- `decision`: reviewed architecture, product, or operational decisions.
- `repo_fact`: stable facts about a workspace, module, or deployment.
- `command_result`: useful command failures, fixes, and verification summaries.
- `command_fix`: reusable command or environment fixes.
- `error_pattern`: known error text and the resolution that worked.
- `session_summary`: reviewed handoff summaries.
- `convention`: coding, testing, documentation, or workflow conventions.

Oracle Agent Memory stores the durable semantic records. The OCM companion
schema stores capture metadata, seed runs, source references, compact tool
output references, and audit events.

## Automatic Extraction

`extract_memories=False` is the default. Automatic extraction can be revisited
after the core curated loop is stable, reviewed, and covered by deletion and
retention controls.
