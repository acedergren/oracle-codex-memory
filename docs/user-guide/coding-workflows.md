# Coding Workflows

## Recall

Call `recall_context` before work where previous decisions, command fixes, or
repo conventions may change the correct implementation path.

## Remember

Call `remember_decision` only when the decision is clear enough that a future
agent should rely on it. Include rationale and tags when they will help later
filtering.

## Record Commands

Call `record_command_result` for:

- failing commands whose fix is useful later;
- verification commands that prove a feature or migration works; and
- environment quirks such as flags needed to avoid unrelated local tooling.

The tool stores a summary, redacted compact output, and a hash of the original
output.

## Seed

Seed packs are JSONL files with stable `id`, `kind`, `text`, and optional
`metadata`. `seed_memory_pack` uses the file checksum to skip identical repeated
runs.

## Summarize

Use `summarize_session` near handoff when the summary is reviewed and worth
future recall.

## Delete

Use `delete_memory_capture` when a capture is incorrect, too broad, stale, or
violates retention expectations.
