# Oracle Codex Memory Overview

Oracle Codex Memory is a Python-first Codex plugin with a FastMCP sidecar.
Oracle Agent Memory remains the retrieval and persistence engine. This package
adds the Codex-specific control plane around it: session tracking, scoped tools,
curated writes, seed packs, compact command-output references, audit events,
install metadata, and operator documentation.

```mermaid
flowchart LR
  Codex["Codex Plugin"] --> MCP["FastMCP Sidecar"]
  MCP --> UseCases["Python Use Cases"]
  UseCases --> OAM["Oracle Agent Memory SDK"]
  UseCases --> Control["OCM Companion Schema"]
  OAM --> DB["Oracle AI Database / ADB"]
  Control --> DB
```

## Design Decisions

- One Python app ships the CLI, FastMCP server, use cases, adapters, migrations,
  seed pack reader, and plugin metadata.
- The package depends on `oracleagentmemory==26.4.0`, `mcp[cli]`, `oracledb`,
  `pydantic`, and `typer`.
- Runtime defaults are conservative: `SchemaPolicy.REQUIRE_EXISTING`,
  `extract_memories=False`, fixed server-side scope, redacted tool-output
  capture, and bounded recall result counts.
- Oracle Agent Memory managed tables are not referenced with database foreign
  keys. OCM stores Agent Memory ids as soft references.
- Local development starts with Oracle AI Database Free Lite and `FREEPDB1`;
  ADB is a deployment profile, not required for the first local loop.

## Source Anchors

- Oracle Agent Memory MCP guide:
  https://docs.oracle.com/en/database/oracle/agent-memory/26.4/agmea/int-mcp-server.html
- Local Oracle AI Database setup:
  https://docs.oracle.com/en/database/oracle/agent-memory/26.4/agmea/run-locally.html
- Oracle Agent Memory security considerations:
  https://docs.oracle.com/en/database/oracle/agent-memory/26.4/agmea/security.html
- PyPI package:
  https://pypi.org/project/oracleagentmemory/
