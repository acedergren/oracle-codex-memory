# MCP API

The FastMCP sidecar exposes a small v1 tool surface. Each tool returns JSON-like
objects with stable keys.

## Tools

- `memory_health_check`: verify the sidecar and memory backend.
- `start_coding_session`: audit the workspace/thread session start.
- `recall_context`: scoped semantic recall with bounded result count.
- `remember_decision`: store a reviewed decision and optional rationale/tags.
- `record_command_result`: store a compact redacted command-output reference and
  a reusable summary.
- `find_similar_error`: recall prior command-result or error-pattern records.
- `summarize_session`: store a reviewed session summary.
- `seed_memory_pack`: seed JSONL memory packs with checksum idempotency.
- `list_memory_captures`: inspect companion capture metadata.
- `delete_memory_capture`: delete companion capture and associated Agent Memory
  record when available.

## Example: remember_decision

```json
{
  "thread_id": "portal-finops-2026-05-26",
  "decision": "Use curated memory writes only in v1.",
  "rationale": "Avoid retaining unreviewed tool output or prompt content.",
  "tags": ["security", "v1"]
}
```

## Example: record_command_result

```json
{
  "thread_id": "portal-finops-2026-05-26",
  "command": "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests",
  "exit_code": 0,
  "summary": "The unit suite passed with third-party pytest plugin autoload disabled.",
  "output": "14 passed in 1.59s"
}
```
