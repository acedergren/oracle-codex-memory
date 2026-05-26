from __future__ import annotations

import sys
import types
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Scope:
    user_id: str = "alice"
    agent_id: str = "codex"
    thread_id: str = "repo-session"


class FakeAgentMemory:
    def __init__(self) -> None:
        self.add_memory_calls: list[dict[str, Any]] = []
        self.search_calls: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    def add_memory(self, content: str, **kwargs: Any) -> str:
        self.add_memory_calls.append({"content": content, **kwargs})
        return "am-123"

    def search(self, query: str, **kwargs: Any) -> list[Any]:
        self.search_calls.append({"query": query, **kwargs})
        return [
            types.SimpleNamespace(
                memory_id="am-123",
                content="Use curated writes only.",
                score=0.91,
                metadata={"kind": "decision"},
            )
        ]

    def delete_memory(self, memory_id: str) -> int:
        self.deleted.append(memory_id)
        return 1


def test_remember_uses_oracle_agent_memory_add_memory_with_fixed_scope() -> None:
    from oracle_codex_memory.adapters.oracle_agent_memory import OracleAgentMemoryAdapter

    memory = FakeAgentMemory()
    adapter = OracleAgentMemoryAdapter(memory)

    memory_id = adapter.remember(
        scope=Scope(),
        text="Use curated writes only.",
        kind="decision",
        metadata={"rationale": "Avoid unreviewed output."},
    )

    assert memory_id == "am-123"
    assert memory.add_memory_calls == [
        {
            "content": "Use curated writes only.",
            "user_id": "alice",
            "agent_id": "codex",
            "thread_id": "repo-session",
            "record_type": "decision",
            "metadata": {"rationale": "Avoid unreviewed output.", "kind": "decision"},
        }
    ]


def test_search_uses_exact_scope_filters_and_record_types() -> None:
    from oracle_codex_memory.adapters.oracle_agent_memory import OracleAgentMemoryAdapter

    memory = FakeAgentMemory()
    adapter = OracleAgentMemoryAdapter(memory)

    results = adapter.search(
        scope=Scope(),
        query="curated",
        kinds=["decision", "convention"],
        max_results=3,
    )

    assert memory.search_calls == [
        {
            "query": "curated",
            "user_id": "alice",
            "agent_id": "codex",
            "thread_id": "repo-session",
            "exact_user_match": True,
            "exact_agent_match": True,
            "exact_thread_match": True,
            "max_results": 3,
            "record_types": ["decision", "convention"],
        }
    ]
    assert results == [
        {
            "memory_id": "am-123",
            "text": "Use curated writes only.",
            "score": 0.91,
            "metadata": {"kind": "decision"},
        }
    ]


def test_delete_uses_delete_memory() -> None:
    from oracle_codex_memory.adapters.oracle_agent_memory import OracleAgentMemoryAdapter

    memory = FakeAgentMemory()
    adapter = OracleAgentMemoryAdapter(memory)

    adapter.delete(memory_id="am-123")

    assert memory.deleted == ["am-123"]


def test_from_config_constructs_oracle_agent_memory_with_26_4_api(monkeypatch) -> None:
    from oracle_codex_memory.adapters.oracle_agent_memory import OracleAgentMemoryAdapter
    from oracle_codex_memory.config import RuntimeMode, SchemaPolicyName, load_config

    constructed: dict[str, Any] = {}

    class FakeSchemaPolicy:
        REQUIRE_EXISTING = "require-existing-enum"

    class FakePool:
        def __init__(self, **kwargs: Any) -> None:
            constructed["pool"] = kwargs

    class FakeEmbedder:
        def __init__(self, **kwargs: Any) -> None:
            constructed["embedder"] = kwargs

    class FakeLlm:
        def __init__(self, **kwargs: Any) -> None:
            constructed["llm"] = kwargs

    class FakeOracleAgentMemory:
        def __init__(self, **kwargs: Any) -> None:
            constructed["agent_memory"] = kwargs

    monkeypatch.setitem(sys.modules, "oracledb", types.SimpleNamespace(SessionPool=FakePool))
    monkeypatch.setitem(
        sys.modules,
        "oracleagentmemory.core",
        types.SimpleNamespace(
            OracleAgentMemory=FakeOracleAgentMemory,
            SchemaPolicy=FakeSchemaPolicy,
        ),
    )
    monkeypatch.setitem(sys.modules, "oracleagentmemory.core.embedders", types.SimpleNamespace())
    monkeypatch.setitem(
        sys.modules,
        "oracleagentmemory.core.embedders.embedder",
        types.SimpleNamespace(Embedder=FakeEmbedder),
    )
    monkeypatch.setitem(sys.modules, "oracleagentmemory.core.llms", types.SimpleNamespace())
    monkeypatch.setitem(
        sys.modules,
        "oracleagentmemory.core.llms.llm",
        types.SimpleNamespace(Llm=FakeLlm),
    )

    config = load_config(
        {
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
            "OCM_USER_ID": "alice",
            "OCM_RUNTIME_MODE": RuntimeMode.RUNTIME.value,
            "OCM_SCHEMA_POLICY": SchemaPolicyName.REQUIRE_EXISTING.value,
            "OCM_EMBEDDING_MODEL": "embed-model",
            "OCM_EMBEDDING_API_BASE": "https://models.example/v1",
            "OCM_EMBEDDING_API_KEY": "embed-key",
            "OCM_LLM_MODEL": "llm-model",
            "OCM_LLM_API_BASE": "https://models.example/v1",
            "OCM_LLM_API_KEY": "llm-key",
            "OCM_LLM_API_TYPE": "openai",
        }
    )

    adapter = OracleAgentMemoryAdapter.from_config(config)

    assert isinstance(adapter, OracleAgentMemoryAdapter)
    assert constructed["pool"] == {
        "user": "ocm",
        "password": "secret",
        "dsn": "localhost:1521/FREEPDB1",
        "min": 1,
        "max": 4,
        "increment": 1,
        "homogeneous": True,
    }
    assert constructed["embedder"] == {
        "model": "embed-model",
        "api_base": "https://models.example/v1",
        "api_key": "embed-key",
    }
    assert constructed["llm"] == {
        "model": "llm-model",
        "api_base": "https://models.example/v1",
        "api_key": "llm-key",
        "api_type": "openai",
    }
    assert constructed["agent_memory"]["connection"].__class__ is FakePool
    assert constructed["agent_memory"]["schema_policy"] == "require-existing-enum"
    assert constructed["agent_memory"]["table_name_prefix"] == "OAM_"
    assert constructed["agent_memory"]["extract_memories"] is False
