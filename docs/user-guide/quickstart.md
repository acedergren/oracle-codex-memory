# Quickstart

## Install For Local Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

Set the minimum environment:

```bash
export OCM_DB_USER='ocm'
export OCM_DB_PASSWORD='<app-user-password>'
export OCM_DB_DSN='localhost:1521/FREEPDB1'
export OCM_USER_ID="$USER"
export OCM_AGENT_ID='codex'
```

For model-backed Agent Memory features, set:

```bash
export OCM_LLM_MODEL='<model>'
export OCM_LLM_API_BASE='https://...'
export OCM_LLM_API_KEY='<secret>'
export OCM_EMBEDDING_MODEL='<embedding-model>'
export OCM_EMBEDDING_API_BASE='https://...'
export OCM_EMBEDDING_API_KEY='<secret>'
```

## Verify

```bash
oracle-codex-memory health
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests
```

## Use In Codex

The plugin root contains:

- `.codex-plugin/plugin.json`
- `.mcp.json`
- `skills/oracle-codex-memory/SKILL.md`
- `assets/seed-packs/oracle-codex-memory-defaults.jsonl`

The `.mcp.json` starts the stdio sidecar with `python3 -m
oracle_codex_memory.mcp_server` and points `PYTHONPATH` at the plugin `src`
directory.
