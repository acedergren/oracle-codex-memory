from __future__ import annotations

import pytest


pytest.importorskip("mcp")


def test_create_mcp_server_with_real_fastmcp_dependency() -> None:
    from oracle_codex_memory.adapters.memory import InMemoryAgentMemory
    from oracle_codex_memory.adapters.repository import InMemoryCompanionRepository
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.mcp_server import create_mcp_server
    from oracle_codex_memory.registry import UseCaseRegistry

    registry = UseCaseRegistry(
        config=load_config({"OCM_USER_ID": "alice"}),
        memory=InMemoryAgentMemory(),
        repository=InMemoryCompanionRepository(),
    )

    server = create_mcp_server(registry)

    assert server is not None

