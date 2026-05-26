# ADB Remote Profile

ADB is a later deployment profile for the same Python package and use-case
surface.

## Configuration

- Use a least-privilege database user for normal runtime.
- Use TCPS with wallet or approved certificate material.
- Keep server certificate validation enabled.
- Store database, LLM, and embedding secrets in a secrets manager such as OCI
  Vault.
- Prefer a separate deletion/admin credential for destructive paths.

## Environment

```bash
export OCM_DB_USER='ocm_runtime'
export OCM_DB_PASSWORD='<from-secret-manager>'
export OCM_DB_DSN='adb-host.example.com:1522/service?wallet_location=/path/to/wallet'
export OCM_USER_ID='<developer-id>'
export OCM_AGENT_ID='codex'
```

Set LLM and embedding provider values with:

```bash
export OCM_LLM_MODEL='<model>'
export OCM_LLM_API_BASE='https://...'
export OCM_LLM_API_KEY='<secret>'
export OCM_EMBEDDING_MODEL='<embedding-model>'
export OCM_EMBEDDING_API_BASE='https://...'
export OCM_EMBEDDING_API_KEY='<secret>'
```

## Runtime Policy

Normal MCP runtime must keep `OCM_SCHEMA_POLICY=REQUIRE_EXISTING`. Use an admin
workflow for migrations and seed operations that require schema changes.
