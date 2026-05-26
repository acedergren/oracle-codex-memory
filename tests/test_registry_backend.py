from __future__ import annotations

from typing import Any


def test_config_backend_defaults_to_in_memory_without_db_env() -> None:
    from oracle_codex_memory.config import MemoryBackend, load_config

    config = load_config({"OCM_USER_ID": "alice"})

    assert config.backend is MemoryBackend.IN_MEMORY


def test_config_backend_defaults_to_oracle_with_db_env() -> None:
    from oracle_codex_memory.config import MemoryBackend, load_config

    config = load_config(
        {
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        }
    )

    assert config.backend is MemoryBackend.ORACLE


def test_oracle_backend_requires_complete_db_env() -> None:
    import pytest

    from oracle_codex_memory.config import ConfigError, load_config

    with pytest.raises(ConfigError, match="OCM_DB_PASSWORD"):
        load_config(
            {
                "OCM_USER_ID": "alice",
                "OCM_BACKEND": "oracle",
                "OCM_DB_USER": "ocm",
                "OCM_DB_DSN": "localhost:1521/FREEPDB1",
            }
        )


def test_build_default_registry_uses_oracle_adapters_when_db_env_exists(monkeypatch) -> None:
    import oracle_codex_memory.registry as registry_module
    from oracle_codex_memory.adapters.repository import InMemoryCompanionRepository
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.registry import build_default_registry

    created: dict[str, Any] = {}

    class FakeOracleMemory:
        @classmethod
        def from_config(cls, config):
            created["memory_config_backend"] = config.backend.value
            return cls()

        def health(self):
            return {"ok": True, "backend": "oracle-agent-memory"}

    class FakeOracleRepository(InMemoryCompanionRepository):
        def __init__(self, *, connection, table_prefix):
            super().__init__()
            created["repository_connection"] = connection
            created["repository_prefix"] = table_prefix

        def health(self):
            return {"ok": True, "schema": "available"}

    monkeypatch.setattr(registry_module, "OracleAgentMemoryAdapter", FakeOracleMemory)
    monkeypatch.setattr(registry_module, "OracleCompanionRepository", FakeOracleRepository)
    monkeypatch.setattr(registry_module, "open_oracle_connection", lambda config: "connection")

    config = load_config(
        {
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        }
    )
    registry = build_default_registry(config)

    assert registry.memory_health_check()["backend"] == "oracle"
    assert created == {
        "memory_config_backend": "oracle",
        "repository_connection": "connection",
        "repository_prefix": "OCM_",
    }


def test_memory_health_check_reports_policy_scope_and_redacts_secrets() -> None:
    from oracle_codex_memory.adapters.memory import InMemoryAgentMemory
    from oracle_codex_memory.adapters.repository import InMemoryCompanionRepository
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.registry import UseCaseRegistry

    config = load_config(
        {
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "super-secret-password",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
            "OCM_BACKEND": "in-memory",
        }
    )
    registry = UseCaseRegistry(
        config=config,
        memory=InMemoryAgentMemory(),
        repository=InMemoryCompanionRepository(),
    )

    health = registry.memory_health_check()
    rendered = str(health)

    assert health["backend"] == "in-memory"
    assert health["scope"] == {"user_id": "alice", "agent_id": "codex"}
    assert health["policy"]["schema_policy"] == "REQUIRE_EXISTING"
    assert health["policy"]["extract_memories"] is False
    assert health["policy"]["allow_raw_tool_output"] is False
    assert "super-secret-password" not in rendered
    assert "localhost:1521/FREEPDB1" not in rendered
