# Quickstart

## Install For Local Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

## Start Oracle Free Lite

Set a SYSTEM password and start Oracle AI Database Free Lite:

```bash
export ORACLE_PWD='CHANGE_ME_ORACLE_SYS_PASSWORD'
scripts/local-oracle-free.sh start
scripts/local-oracle-free.sh logs
```

Wait until the logs say the database is ready, then create the local `ocm` app
user in `FREEPDB1`:

```bash
sqlplus system/"$ORACLE_PWD"@localhost:1521/FREEPDB1 @scripts/create-local-user.sql
```

The SQL file contains `CHANGE_ME_OCM_PASSWORD`; edit or copy the statement with
your local password before running it.

## Configure Environment

Start from `.env.example` and set real local values:

```bash
export OCM_BACKEND='oracle'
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

## Local V1 Smoke Path

```bash
export OCM_RUNTIME_MODE='admin'
export OCM_SCHEMA_POLICY='CREATE_IF_NECESSARY'
```

First local install:

```bash
oracle-codex-memory init-db --apply
```

Future schema upgrades use the same admin profile:

```bash
oracle-codex-memory migrate
```

```bash
export OCM_RUNTIME_MODE='runtime'
export OCM_SCHEMA_POLICY='REQUIRE_EXISTING'
oracle-codex-memory health
oracle-codex-memory seed assets/seed-packs/oracle-codex-memory-defaults.jsonl --thread-id local-v1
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
