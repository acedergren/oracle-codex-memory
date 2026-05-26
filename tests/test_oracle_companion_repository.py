from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class FakeCursor:
    def __init__(self, rows: list[tuple[Any, ...]] | None = None, rowcount: int = 1) -> None:
        self.rows = rows or []
        self.rowcount = rowcount
        self.executions: list[tuple[str, dict[str, Any]]] = []

    def execute(self, sql: str, binds: dict[str, Any] | None = None) -> None:
        self.executions.append((sql, binds or {}))

    def fetchone(self) -> tuple[Any, ...] | None:
        return self.rows.pop(0) if self.rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        rows = self.rows
        self.rows = []
        return rows

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, *args: Any) -> None:
        return None


class FakeConnection:
    def __init__(self, rows: list[tuple[Any, ...]] | None = None, rowcount: int = 1) -> None:
        self.cursor_instance = FakeCursor(rows=rows, rowcount=rowcount)
        self.commits = 0

    def cursor(self) -> FakeCursor:
        return self.cursor_instance

    def commit(self) -> None:
        self.commits += 1


def test_save_capture_inserts_json_metadata_with_soft_agent_memory_reference() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository
    from oracle_codex_memory.models import MemoryCapture, MemoryScope

    connection = FakeConnection()
    repository = OracleCompanionRepository(connection=connection)
    capture = MemoryCapture(
        capture_id="cap-1",
        scope=MemoryScope(user_id="alice", agent_id="codex", thread_id="thread-1"),
        kind="decision",
        text="Use curated writes only.",
        metadata={"tags": ["security"], "rationale": "Reviewed."},
        agent_memory_id="am-1",
    )

    repository.save_capture(capture)

    sql, binds = connection.cursor_instance.executions[0]
    assert "INSERT INTO OCM_MEMORY_CAPTURE" in sql
    assert "REFERENCES OAM_" not in sql
    assert binds["capture_id"] == "cap-1"
    assert binds["thread_id"] == "thread-1"
    assert binds["user_id"] == "alice"
    assert binds["agent_id"] == "codex"
    assert binds["kind"] == "decision"
    assert binds["text"] == "Use curated writes only."
    assert binds["agent_memory_id"] == "am-1"
    assert binds["metadata_json"] == '{"rationale":"Reviewed.","tags":["security"]}'
    assert connection.commits == 1


def test_save_tool_output_ref_uses_expected_bind_names() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository
    from oracle_codex_memory.models import MemoryScope, ToolOutputRef

    connection = FakeConnection()
    repository = OracleCompanionRepository(connection=connection)
    ref = ToolOutputRef(
        ref_id="tool-1",
        scope=MemoryScope(user_id="alice", agent_id="codex", thread_id="thread-1"),
        command="pytest",
        exit_code=1,
        text="FAILED",
        original_sha256="abc123",
        truncated=True,
    )

    repository.save_tool_output_ref(ref)

    sql, binds = connection.cursor_instance.executions[0]
    assert "INSERT INTO OCM_TOOL_OUTPUT_REF" in sql
    assert set(binds) == {
        "tool_output_ref_id",
        "thread_id",
        "command_text",
        "exit_code",
        "output_sha256",
        "output_text",
        "truncated",
        "created_at",
    }
    assert binds["truncated"] == 1
    assert connection.commits == 1


def test_list_captures_deserializes_json_and_rebuilds_scope() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository

    created_at = datetime(2026, 5, 26, tzinfo=timezone.utc)
    connection = FakeConnection(
        rows=[
            (
                "cap-1",
                "thread-1",
                "alice",
                "codex",
                "decision",
                "Use curated writes only.",
                '{"tags":["security"]}',
                "am-1",
                created_at,
            )
        ]
    )
    repository = OracleCompanionRepository(connection=connection)

    captures = repository.list_captures(thread_id="thread-1", kind="decision")

    assert len(captures) == 1
    assert captures[0].capture_id == "cap-1"
    assert captures[0].scope.user_id == "alice"
    assert captures[0].scope.agent_id == "codex"
    assert captures[0].scope.thread_id == "thread-1"
    assert captures[0].metadata == {"tags": ["security"]}
    assert captures[0].agent_memory_id == "am-1"
    sql, binds = connection.cursor_instance.executions[0]
    assert "THREAD_ID = :thread_id" in sql
    assert "KIND = :kind" in sql
    assert binds == {"thread_id": "thread-1", "kind": "decision"}


def test_delete_capture_returns_deleted_capture_after_delete() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository

    created_at = datetime(2026, 5, 26, tzinfo=timezone.utc)
    connection = FakeConnection(
        rows=[
            (
                "cap-1",
                "thread-1",
                "alice",
                "codex",
                "decision",
                "Use curated writes only.",
                "{}",
                "am-1",
                created_at,
            )
        ]
    )
    repository = OracleCompanionRepository(connection=connection)

    deleted = repository.delete_capture(capture_id="cap-1")

    assert deleted is not None
    assert deleted.capture_id == "cap-1"
    assert deleted.agent_memory_id == "am-1"
    assert "SELECT" in connection.cursor_instance.executions[0][0]
    assert "DELETE FROM OCM_MEMORY_CAPTURE" in connection.cursor_instance.executions[1][0]
    assert connection.cursor_instance.executions[1][1] == {"capture_id": "cap-1"}
    assert connection.commits == 1


def test_seed_run_lookup_and_save_use_pack_checksum_key() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository
    from oracle_codex_memory.models import SeedRun

    created_at = datetime(2026, 5, 26, tzinfo=timezone.utc)
    connection = FakeConnection(rows=[("seedrun-1", "pack", "checksum", 2, 2, 0, created_at)])
    repository = OracleCompanionRepository(connection=connection)

    found = repository.get_seed_run(pack_id="pack", checksum="checksum")
    repository.save_seed_run(
        SeedRun(
            run_id="seedrun-2",
            pack_id="pack",
            checksum="checksum-2",
            records_seen=3,
            records_written=3,
            dry_run=False,
        )
    )

    assert found is not None
    assert found.run_id == "seedrun-1"
    assert connection.cursor_instance.executions[0][1] == {
        "pack_id": "pack",
        "checksum": "checksum",
    }
    insert_sql, binds = connection.cursor_instance.executions[1]
    assert "MERGE INTO OCM_SEED_PACK" in insert_sql
    assert binds["pack_id"] == "pack"
    assert connection.cursor_instance.executions[2][1]["seed_run_id"] == "seedrun-2"


def test_audit_serializes_scope_and_metadata() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository
    from oracle_codex_memory.models import AuditEvent, MemoryScope

    connection = FakeConnection()
    repository = OracleCompanionRepository(connection=connection)

    repository.audit(
        AuditEvent(
            event_id="audit-1",
            event_type="remember_decision",
            scope=MemoryScope(user_id="alice", agent_id="codex", thread_id="thread-1"),
            metadata={"capture_id": "cap-1"},
        )
    )

    sql, binds = connection.cursor_instance.executions[0]
    assert "INSERT INTO OCM_AUDIT_EVENT" in sql
    assert binds["audit_event_id"] == "audit-1"
    assert binds["event_type"] == "remember_decision"
    assert binds["user_id"] == "alice"
    assert binds["agent_id"] == "codex"
    assert binds["thread_id"] == "thread-1"
    assert binds["metadata_json"] == '{"capture_id":"cap-1"}'


def test_health_checks_companion_schema_without_leaking_connection_details() -> None:
    from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository

    connection = FakeConnection()
    repository = OracleCompanionRepository(connection=connection)

    health = repository.health()

    assert health == {"ok": True, "db_connectivity": "ok", "schema": "available"}
    sql, binds = connection.cursor_instance.executions[0]
    assert "SELECT 1 FROM OCM_WORKSPACE WHERE 1 = 0" in sql
    assert binds == {}
