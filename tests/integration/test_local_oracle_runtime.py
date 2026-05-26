from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest

from oracle_codex_memory.config import load_config
from oracle_codex_memory.migrations import MigrationRunner, companion_schema_sql, drop_schema_sql
from oracle_codex_memory.registry import build_default_registry, open_oracle_connection
from oracle_codex_memory.use_cases import (
    DeleteMemoryCaptureRequest,
    ListMemoryCapturesRequest,
    RecallContextRequest,
    RecordCommandResultRequest,
    RememberDecisionRequest,
    SeedMemoryPackRequest,
)


pytestmark = pytest.mark.skipif(
    os.getenv("OCM_INTEGRATION") != "1",
    reason="Set OCM_INTEGRATION=1 to run local Oracle integration tests.",
)


REQUIRED_ENV = ["OCM_DB_USER", "OCM_DB_PASSWORD", "OCM_DB_DSN", "OCM_USER_ID"]
MODEL_ENV = [
    "OCM_LLM_MODEL",
    "OCM_LLM_API_BASE",
    "OCM_LLM_API_KEY",
    "OCM_EMBEDDING_MODEL",
    "OCM_EMBEDDING_API_BASE",
    "OCM_EMBEDDING_API_KEY",
]


@pytest.fixture()
def integration_env(monkeypatch):
    missing = [name for name in REQUIRED_ENV if not os.getenv(name)]
    if missing:
        pytest.skip(f"Missing required integration env vars: {', '.join(missing)}")
    missing_models = [name for name in MODEL_ENV if not os.getenv(name)]
    if missing_models:
        pytest.skip(f"Missing model integration env vars: {', '.join(missing_models)}")

    suffix = uuid4().hex[:8].upper()
    monkeypatch.setenv("OCM_BACKEND", "oracle")
    monkeypatch.setenv("OCM_TABLE_PREFIX", f"OCM_IT_{suffix}_")
    monkeypatch.setenv("OCM_AGENT_MEMORY_PREFIX", f"OAM_IT_{suffix}_")
    monkeypatch.setenv("OCM_AGENT_ID", "codex")
    monkeypatch.setenv("OCM_RUNTIME_MODE", "admin")
    monkeypatch.setenv("OCM_SCHEMA_POLICY", "CREATE_IF_NECESSARY")
    yield

    cleanup_config = load_config()
    connection = open_oracle_connection(cleanup_config)
    try:
        MigrationRunner(connection).apply(drop_schema_sql(table_prefix=cleanup_config.table_prefix))
    finally:
        try:
            connection.close()
        except AttributeError:
            pass


def test_local_oracle_runtime_end_to_end(integration_env, tmp_path: Path, monkeypatch) -> None:
    admin_config = load_config()
    connection = open_oracle_connection(admin_config)
    MigrationRunner(connection).apply(companion_schema_sql(table_prefix=admin_config.table_prefix))
    try:
        connection.close()
    except AttributeError:
        pass

    registry = build_default_registry(admin_config)
    health = registry.memory_health_check()
    assert health["backend"] == "oracle"
    assert health["scope"]["user_id"] == admin_config.user_id

    decision = registry.remember_decision(
        RememberDecisionRequest(
            thread_id="integration-thread",
            decision="Use curated writes only in Local V1 integration tests.",
            rationale="This proves Oracle-backed persistence works.",
            tags=["integration"],
        )
    )
    assert decision.capture_id
    assert decision.agent_memory_id

    recall = registry.recall_context(
        RecallContextRequest(
            thread_id="integration-thread",
            query="curated writes",
            kinds=["decision"],
            max_results=5,
        )
    )
    assert recall["results"]

    command = registry.record_command_result(
        RecordCommandResultRequest(
            thread_id="integration-thread",
            command="pytest",
            exit_code=0,
            output="OCM_DB_PASSWORD=do-not-store\n15 passed",
            summary="Integration command completed successfully.",
        )
    )
    assert command.tool_output_ref_id

    seed_pack = tmp_path / "seed.jsonl"
    seed_pack.write_text(
        '{"id":"integration-seed","kind":"convention","text":"Integration seed writes are idempotent."}\n',
        encoding="utf-8",
    )
    seeded = registry.seed_memory_pack(
        SeedMemoryPackRequest(
            thread_id="integration-thread",
            pack_path=seed_pack,
            dry_run=False,
        )
    )
    seeded_again = registry.seed_memory_pack(
        SeedMemoryPackRequest(
            thread_id="integration-thread",
            pack_path=seed_pack,
            dry_run=False,
        )
    )
    assert seeded.written == 1
    assert seeded_again.skipped is True

    captures = registry.list_memory_captures(
        ListMemoryCapturesRequest(thread_id="integration-thread")
    )
    assert len(captures["captures"]) >= 3

    deleted = registry.delete_memory_capture(
        DeleteMemoryCaptureRequest(capture_id=decision.capture_id)
    )
    assert deleted == {"deleted": True, "capture_id": decision.capture_id}
