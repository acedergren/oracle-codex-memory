from __future__ import annotations

import pytest


def base_env() -> dict[str, str]:
    return {
        "OCM_DB_USER": "ocm_user",
        "OCM_DB_PASSWORD": "secret-password",
        "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        "OCM_USER_ID": "alice",
        "OCM_LLM_MODEL": "gpt-4.1-mini",
        "OCM_LLM_API_BASE": "https://models.example/v1",
        "OCM_LLM_API_KEY": "llm-key",
        "OCM_EMBEDDING_MODEL": "text-embedding-3-small",
        "OCM_EMBEDDING_API_BASE": "https://models.example/v1",
        "OCM_EMBEDDING_API_KEY": "embed-key",
    }


def test_config_uses_secure_runtime_defaults() -> None:
    from oracle_codex_memory.config import SchemaPolicyName, load_config

    config = load_config(base_env())

    assert config.user_id == "alice"
    assert config.agent_id == "codex"
    assert config.table_prefix == "OCM_"
    assert config.agent_memory_prefix == "OAM_"
    assert config.schema_policy is SchemaPolicyName.REQUIRE_EXISTING
    assert config.extract_memories is False
    assert config.allow_raw_tool_output is False


def test_config_requires_explicit_user_scope() -> None:
    from oracle_codex_memory.config import ConfigError, load_config

    env = base_env()
    env.pop("OCM_USER_ID")

    with pytest.raises(ConfigError, match="OCM_USER_ID"):
        load_config(env)


def test_runtime_rejects_destructive_schema_policy() -> None:
    from oracle_codex_memory.config import ConfigError, load_config

    env = base_env() | {"OCM_SCHEMA_POLICY": "RECREATE"}

    with pytest.raises(ConfigError, match="RECREATE"):
        load_config(env)


def test_admin_mode_allows_bootstrap_schema_policies() -> None:
    from oracle_codex_memory.config import RuntimeMode, SchemaPolicyName, load_config

    env = base_env() | {
        "OCM_RUNTIME_MODE": "admin",
        "OCM_SCHEMA_POLICY": "CREATE_IF_NECESSARY",
    }

    config = load_config(env)

    assert config.runtime_mode is RuntimeMode.ADMIN
    assert config.schema_policy is SchemaPolicyName.CREATE_IF_NECESSARY


def test_scope_ignores_caller_supplied_user_id() -> None:
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.scope import build_scope

    config = load_config(base_env())

    scope = build_scope(
        config,
        thread_id="workspace-session",
        caller_user_id="mallory",
    )

    assert scope.user_id == "alice"
    assert scope.agent_id == "codex"
    assert scope.thread_id == "workspace-session"


def test_tool_output_compaction_redacts_secrets_and_keeps_hash() -> None:
    from oracle_codex_memory.redaction import compact_tool_output

    snapshot = compact_tool_output(
        "OPENAI_API_KEY=sk-test\npassword = hunter2\nAuthorization: Bearer abc.def\nplain",
        max_chars=48,
    )

    assert "sk-test" not in snapshot.text
    assert "hunter2" not in snapshot.text
    assert "abc.def" not in snapshot.text
    assert "[REDACTED]" in snapshot.text
    assert snapshot.original_sha256
    assert snapshot.truncated is True


def test_raw_tool_output_requires_explicit_runtime_enablement() -> None:
    from oracle_codex_memory.redaction import RawToolOutputRejected, compact_tool_output

    with pytest.raises(RawToolOutputRejected):
        compact_tool_output("full logs", raw_log_opt_in=True, allow_raw=False)
