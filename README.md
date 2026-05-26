# Oracle Codex Memory

`oracle-codex-memory` is a Python-first Codex plugin scaffold for a FastMCP
sidecar backed by Oracle Agent Memory and an `OCM_` companion schema.

The v1 contract is deliberately conservative:

- curated memory writes only;
- fixed server-side `user_id`, `agent_id`, and `thread_id` scoping;
- compact, redacted command/tool-output references by default;
- reversible companion-schema migrations; and
- a Codex plugin manifest plus `.mcp.json` for local stdio startup.

Run the unit suite with plugin autoload disabled if your global Python has
unrelated pytest plugins installed:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests
```
