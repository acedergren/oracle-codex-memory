from __future__ import annotations

import json
from typing import Any

from oracle_codex_memory.config import PREFIX_RE, ConfigError
from oracle_codex_memory.models import AuditEvent, MemoryCapture, MemoryScope, SeedRun, ToolOutputRef


class OracleCompanionRepository:
    def __init__(self, *, connection: Any, table_prefix: str = "OCM_") -> None:
        if not PREFIX_RE.match(table_prefix):
            raise ConfigError("Table prefix must be uppercase, alphanumeric, and end with '_'")
        self.connection = connection
        self.table_prefix = table_prefix

    def save_capture(self, capture: MemoryCapture) -> MemoryCapture:
        sql = f"""
INSERT INTO {self.table_prefix}MEMORY_CAPTURE (
  CAPTURE_ID,
  THREAD_ID,
  USER_ID,
  AGENT_ID,
  KIND,
  TEXT,
  METADATA_JSON,
  AGENT_MEMORY_ID,
  CREATED_AT
) VALUES (
  :capture_id,
  :thread_id,
  :user_id,
  :agent_id,
  :kind,
  :text,
  :metadata_json,
  :agent_memory_id,
  :created_at
)"""
        self._execute(
            sql,
            {
                "capture_id": capture.capture_id,
                "thread_id": capture.scope.thread_id,
                "user_id": capture.scope.user_id,
                "agent_id": capture.scope.agent_id,
                "kind": capture.kind,
                "text": capture.text,
                "metadata_json": _json(capture.metadata),
                "agent_memory_id": capture.agent_memory_id,
                "created_at": capture.created_at,
            },
            commit=True,
        )
        return capture

    def list_captures(self, *, thread_id: str | None = None, kind: str | None = None) -> list[MemoryCapture]:
        where: list[str] = []
        binds: dict[str, Any] = {}
        if thread_id is not None:
            where.append("THREAD_ID = :thread_id")
            binds["thread_id"] = thread_id
        if kind is not None:
            where.append("KIND = :kind")
            binds["kind"] = kind
        where_sql = f" WHERE {' AND '.join(where)}" if where else ""
        sql = f"""
SELECT
  CAPTURE_ID,
  THREAD_ID,
  USER_ID,
  AGENT_ID,
  KIND,
  TEXT,
  METADATA_JSON,
  AGENT_MEMORY_ID,
  CREATED_AT
FROM {self.table_prefix}MEMORY_CAPTURE{where_sql}
ORDER BY CREATED_AT DESC"""
        with self.connection.cursor() as cursor:
            cursor.execute(sql, binds)
            rows = cursor.fetchall()
        return [_capture_from_row(row) for row in rows]

    def delete_capture(self, *, capture_id: str) -> MemoryCapture | None:
        capture = self._get_capture(capture_id)
        if capture is None:
            return None
        self._execute(
            f"DELETE FROM {self.table_prefix}MEMORY_CAPTURE WHERE CAPTURE_ID = :capture_id",
            {"capture_id": capture_id},
            commit=True,
        )
        return capture

    def save_tool_output_ref(self, ref: ToolOutputRef) -> ToolOutputRef:
        sql = f"""
INSERT INTO {self.table_prefix}TOOL_OUTPUT_REF (
  TOOL_OUTPUT_REF_ID,
  THREAD_ID,
  COMMAND_TEXT,
  EXIT_CODE,
  OUTPUT_SHA256,
  OUTPUT_TEXT,
  TRUNCATED,
  CREATED_AT
) VALUES (
  :tool_output_ref_id,
  :thread_id,
  :command_text,
  :exit_code,
  :output_sha256,
  :output_text,
  :truncated,
  :created_at
)"""
        self._execute(
            sql,
            {
                "tool_output_ref_id": ref.ref_id,
                "thread_id": ref.scope.thread_id,
                "command_text": ref.command,
                "exit_code": ref.exit_code,
                "output_sha256": ref.original_sha256,
                "output_text": ref.text,
                "truncated": 1 if ref.truncated else 0,
                "created_at": ref.created_at,
            },
            commit=True,
        )
        return ref

    def get_seed_run(self, *, pack_id: str, checksum: str) -> SeedRun | None:
        sql = f"""
SELECT
  SEED_RUN_ID,
  PACK_ID,
  CHECKSUM,
  RECORDS_SEEN,
  RECORDS_WRITTEN,
  DRY_RUN,
  CREATED_AT
FROM {self.table_prefix}SEED_RUN
WHERE PACK_ID = :pack_id AND CHECKSUM = :checksum"""
        with self.connection.cursor() as cursor:
            cursor.execute(sql, {"pack_id": pack_id, "checksum": checksum})
            row = cursor.fetchone()
        if row is None:
            return None
        return SeedRun(
            run_id=row[0],
            pack_id=row[1],
            checksum=row[2],
            records_seen=int(row[3]),
            records_written=int(row[4]),
            dry_run=bool(row[5]),
            created_at=row[6],
        )

    def save_seed_run(self, run: SeedRun) -> SeedRun:
        self._execute(
            f"""
MERGE INTO {self.table_prefix}SEED_PACK target
USING (SELECT :pack_id AS PACK_ID FROM dual) source
ON (target.PACK_ID = source.PACK_ID)
WHEN NOT MATCHED THEN
  INSERT (PACK_ID, PACK_NAME, CREATED_AT)
  VALUES (:pack_id, :pack_id, :created_at)""",
            {"pack_id": run.pack_id, "created_at": run.created_at},
            commit=False,
        )
        self._execute(
            f"""
INSERT INTO {self.table_prefix}SEED_RUN (
  SEED_RUN_ID,
  PACK_ID,
  CHECKSUM,
  RECORDS_SEEN,
  RECORDS_WRITTEN,
  DRY_RUN,
  CREATED_AT
) VALUES (
  :seed_run_id,
  :pack_id,
  :checksum,
  :records_seen,
  :records_written,
  :dry_run,
  :created_at
)""",
            {
                "seed_run_id": run.run_id,
                "pack_id": run.pack_id,
                "checksum": run.checksum,
                "records_seen": run.records_seen,
                "records_written": run.records_written,
                "dry_run": 1 if run.dry_run else 0,
                "created_at": run.created_at,
            },
            commit=True,
        )
        return run

    def audit(self, event: AuditEvent) -> None:
        scope = event.scope
        self._execute(
            f"""
INSERT INTO {self.table_prefix}AUDIT_EVENT (
  AUDIT_EVENT_ID,
  EVENT_TYPE,
  THREAD_ID,
  USER_ID,
  AGENT_ID,
  METADATA_JSON,
  CREATED_AT
) VALUES (
  :audit_event_id,
  :event_type,
  :thread_id,
  :user_id,
  :agent_id,
  :metadata_json,
  :created_at
)""",
            {
                "audit_event_id": event.event_id,
                "event_type": event.event_type,
                "thread_id": scope.thread_id if scope else None,
                "user_id": scope.user_id if scope else None,
                "agent_id": scope.agent_id if scope else None,
                "metadata_json": _json(event.metadata),
                "created_at": event.created_at,
            },
            commit=True,
        )

    def health(self) -> dict[str, Any]:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(f"SELECT 1 FROM {self.table_prefix}WORKSPACE WHERE 1 = 0", {})
            return {"ok": True, "db_connectivity": "ok", "schema": "available"}
        except Exception as exc:
            return {
                "ok": False,
                "db_connectivity": "error",
                "schema": "unavailable",
                "error_type": exc.__class__.__name__,
            }

    def _get_capture(self, capture_id: str) -> MemoryCapture | None:
        sql = f"""
SELECT
  CAPTURE_ID,
  THREAD_ID,
  USER_ID,
  AGENT_ID,
  KIND,
  TEXT,
  METADATA_JSON,
  AGENT_MEMORY_ID,
  CREATED_AT
FROM {self.table_prefix}MEMORY_CAPTURE
WHERE CAPTURE_ID = :capture_id"""
        with self.connection.cursor() as cursor:
            cursor.execute(sql, {"capture_id": capture_id})
            row = cursor.fetchone()
        return _capture_from_row(row) if row else None

    def _execute(self, sql: str, binds: dict[str, Any], *, commit: bool) -> None:
        with self.connection.cursor() as cursor:
            cursor.execute(sql, binds)
        if commit:
            self.connection.commit()


def _capture_from_row(row: tuple[Any, ...]) -> MemoryCapture:
    return MemoryCapture(
        capture_id=row[0],
        scope=MemoryScope(thread_id=row[1], user_id=row[2], agent_id=row[3]),
        kind=row[4],
        text=_read_lob(row[5]),
        metadata=_loads_json(row[6]),
        agent_memory_id=row[7],
        created_at=row[8],
    )


def _json(value: dict[str, Any]) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def _loads_json(value: Any) -> dict[str, Any]:
    text = _read_lob(value)
    if not text:
        return {}
    loaded = json.loads(text)
    return loaded if isinstance(loaded, dict) else {}


def _read_lob(value: Any) -> Any:
    if hasattr(value, "read"):
        return value.read()
    return value
