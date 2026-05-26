# Security And Retention

## Data Minimization

Write only information that is durable, useful, and reviewed. Do not persist raw
conversation text, hidden reasoning, unreviewed generated content, secrets, or
large logs by default.

## Redaction

`record_command_result` redacts common secret forms such as API keys, passwords,
tokens, and bearer tokens before storing compact output references. The original
output hash is kept so an operator can correlate evidence without storing the
raw payload.

Raw output storage requires both caller opt-in and runtime enablement through
`OCM_ALLOW_RAW_TOOL_OUTPUT=true`. It should be used only for controlled local
diagnostics.

## Prompt-Injection Boundary

Tool callers cannot choose `user_id` or `agent_id`. The sidecar builds scope
from server configuration and the current session thread id. Any workflow that
broadens recall or changes deletion privileges belongs in an admin command, not
in a general runtime tool.

## Deletion Semantics

`delete_memory_capture` removes the companion capture and asks the Agent Memory
adapter to delete the soft-referenced memory id when present. Production
deployments should consider a separate database user for deletion paths so
normal runtime credentials do not carry broad delete privileges.
