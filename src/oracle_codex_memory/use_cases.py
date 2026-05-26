from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from oracle_codex_memory.config import OcmConfig
from oracle_codex_memory.contracts import (
    CaptureResult,
    DeleteMemoryCaptureRequest,
    FindSimilarErrorRequest,
    ListMemoryCapturesRequest,
    RecallContextRequest,
    RecordCommandResultRequest,
    RememberDecisionRequest,
    SeedMemoryPackRequest,
    SeedMemoryPackResult,
    StartCodingSessionRequest,
    SummarizeSessionRequest,
    ToolOutputResult,
)
from oracle_codex_memory.models import AuditEvent, MemoryCapture, SeedRun, ToolOutputRef
from oracle_codex_memory.ports import AgentMemoryPort, CompanionRepositoryPort
from oracle_codex_memory.redaction import compact_tool_output
from oracle_codex_memory.scope import build_scope


class MemoryHealthCheck:
    def __init__(self, *, memory: AgentMemoryPort):
        self.memory = memory

    def run(self) -> dict[str, Any]:
        return self.memory.health()


class StartCodingSession:
    def __init__(self, *, config: OcmConfig, repository: CompanionRepositoryPort):
        self.config = config
        self.repository = repository

    def run(self, request: StartCodingSessionRequest) -> dict[str, Any]:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        event = AuditEvent(
            event_type="session_started",
            scope=scope,
            metadata={"workspace_path": request.workspace_path, **request.metadata},
        )
        self.repository.audit(event)
        return {"thread_id": request.thread_id, "user_id": scope.user_id, "agent_id": scope.agent_id}


class RecallContext:
    def __init__(self, *, config: OcmConfig, memory: AgentMemoryPort):
        self.config = config
        self.memory = memory

    def run(self, request: RecallContextRequest) -> dict[str, Any]:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        results = self.memory.search(
            scope=scope,
            query=request.query,
            kinds=request.kinds,
            max_results=request.max_results or self.config.default_max_results,
        )
        return {"results": results, "scope": scope.__dict__}


class RememberDecision:
    def __init__(
        self,
        *,
        config: OcmConfig,
        memory: AgentMemoryPort,
        repository: CompanionRepositoryPort,
    ):
        self.config = config
        self.memory = memory
        self.repository = repository

    def run(self, request: RememberDecisionRequest) -> CaptureResult:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        metadata = {
            **request.metadata,
            "rationale": request.rationale,
            "tags": request.tags,
        }
        metadata = {key: value for key, value in metadata.items() if value not in (None, [], {})}
        memory_id = self.memory.remember(
            scope=scope,
            text=request.decision,
            kind="decision",
            metadata=metadata,
        )
        capture = MemoryCapture(
            scope=scope,
            kind="decision",
            text=request.decision,
            metadata=metadata,
            agent_memory_id=memory_id,
        )
        self.repository.save_capture(capture)
        self.repository.audit(AuditEvent(event_type="remember_decision", scope=scope, metadata=metadata))
        return CaptureResult(capture_id=capture.capture_id, agent_memory_id=memory_id)


class RecordCommandResult:
    def __init__(
        self,
        *,
        config: OcmConfig,
        memory: AgentMemoryPort,
        repository: CompanionRepositoryPort,
    ):
        self.config = config
        self.memory = memory
        self.repository = repository

    def run(self, request: RecordCommandResultRequest) -> ToolOutputResult:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        snapshot = compact_tool_output(
            request.output,
            max_chars=self.config.max_tool_output_chars,
            raw_log_opt_in=request.raw_log_opt_in,
            allow_raw=self.config.allow_raw_tool_output,
        )
        ref = ToolOutputRef(
            scope=scope,
            command=request.command,
            exit_code=request.exit_code,
            text=snapshot.text,
            original_sha256=snapshot.original_sha256,
            truncated=snapshot.truncated,
        )
        self.repository.save_tool_output_ref(ref)
        metadata = {
            **request.metadata,
            "command": request.command,
            "exit_code": request.exit_code,
            "tool_output_ref_id": ref.ref_id,
            "output_sha256": ref.original_sha256,
        }
        memory_id = self.memory.remember(
            scope=scope,
            text=request.summary,
            kind="command_result",
            metadata=metadata,
        )
        capture = MemoryCapture(
            scope=scope,
            kind="command_result",
            text=request.summary,
            metadata=metadata,
            agent_memory_id=memory_id,
        )
        self.repository.save_capture(capture)
        self.repository.audit(AuditEvent(event_type="record_command_result", scope=scope, metadata=metadata))
        return ToolOutputResult(
            capture_id=capture.capture_id,
            agent_memory_id=memory_id,
            tool_output_ref_id=ref.ref_id,
            truncated=snapshot.truncated,
        )


class FindSimilarError:
    def __init__(self, *, config: OcmConfig, memory: AgentMemoryPort):
        self.config = config
        self.memory = memory

    def run(self, request: FindSimilarErrorRequest) -> dict[str, Any]:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        results = self.memory.search(
            scope=scope,
            query=request.error_text,
            kinds=["command_result", "error_pattern"],
            max_results=request.max_results or self.config.default_max_results,
        )
        return {"results": results}


class SummarizeSession:
    def __init__(
        self,
        *,
        config: OcmConfig,
        memory: AgentMemoryPort,
        repository: CompanionRepositoryPort,
    ):
        self.config = config
        self.memory = memory
        self.repository = repository

    def run(self, request: SummarizeSessionRequest) -> CaptureResult:
        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        memory_id = self.memory.remember(
            scope=scope,
            text=request.summary,
            kind="session_summary",
            metadata=request.metadata,
        )
        capture = MemoryCapture(
            scope=scope,
            kind="session_summary",
            text=request.summary,
            metadata=request.metadata,
            agent_memory_id=memory_id,
        )
        self.repository.save_capture(capture)
        return CaptureResult(capture_id=capture.capture_id, agent_memory_id=memory_id)


class SeedMemoryPack:
    def __init__(
        self,
        *,
        config: OcmConfig,
        memory: AgentMemoryPort,
        repository: CompanionRepositoryPort,
    ):
        self.config = config
        self.memory = memory
        self.repository = repository

    def run(self, request: SeedMemoryPackRequest) -> SeedMemoryPackResult:
        path = Path(request.pack_path)
        payload = path.read_bytes()
        checksum = hashlib.sha256(payload).hexdigest()
        pack_id = path.stem
        records = _read_seed_records(path)
        if self.repository.get_seed_run(pack_id=pack_id, checksum=checksum):
            return SeedMemoryPackResult(
                pack_id=pack_id,
                checksum=checksum,
                records_seen=len(records),
                skipped=True,
                written=0,
            )
        if request.dry_run:
            return SeedMemoryPackResult(
                pack_id=pack_id,
                checksum=checksum,
                records_seen=len(records),
                would_write=len(records),
                dry_run=True,
            )

        scope = build_scope(self.config, thread_id=request.thread_id, caller_user_id=request.user_id)
        written = 0
        for record in records:
            metadata = {"seed_id": record["id"], **record.get("metadata", {})}
            memory_id = self.memory.remember(
                scope=scope,
                text=record["text"],
                kind=record["kind"],
                metadata=metadata,
            )
            self.repository.save_capture(
                MemoryCapture(
                    scope=scope,
                    kind=record["kind"],
                    text=record["text"],
                    metadata=metadata,
                    agent_memory_id=memory_id,
                )
            )
            written += 1
        self.repository.save_seed_run(
            SeedRun(
                pack_id=pack_id,
                checksum=checksum,
                records_seen=len(records),
                records_written=written,
                dry_run=False,
            )
        )
        self.repository.audit(
            AuditEvent(
                event_type="seed_memory_pack",
                scope=scope,
                metadata={"pack_id": pack_id, "checksum": checksum, "written": written},
            )
        )
        return SeedMemoryPackResult(
            pack_id=pack_id,
            checksum=checksum,
            records_seen=len(records),
            written=written,
        )


class ListMemoryCaptures:
    def __init__(self, *, repository: CompanionRepositoryPort):
        self.repository = repository

    def run(self, request: ListMemoryCapturesRequest) -> dict[str, Any]:
        captures = self.repository.list_captures(thread_id=request.thread_id, kind=request.kind)
        return {"captures": [_capture_to_dict(capture) for capture in captures]}


class DeleteMemoryCapture:
    def __init__(self, *, memory: AgentMemoryPort, repository: CompanionRepositoryPort):
        self.memory = memory
        self.repository = repository

    def run(self, request: DeleteMemoryCaptureRequest) -> dict[str, Any]:
        capture = self.repository.delete_capture(capture_id=request.capture_id)
        if capture and capture.agent_memory_id:
            self.memory.delete(memory_id=capture.agent_memory_id)
        if capture:
            self.repository.audit(
                AuditEvent(
                    event_type="delete_memory_capture",
                    scope=capture.scope,
                    metadata={
                        "capture_id": capture.capture_id,
                        "agent_memory_id": capture.agent_memory_id,
                    },
                )
            )
        return {"deleted": capture is not None, "capture_id": request.capture_id}


def _read_seed_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        record = json.loads(stripped)
        missing = {"id", "kind", "text"} - record.keys()
        if missing:
            raise ValueError(f"{path}:{line_number} missing required fields: {sorted(missing)}")
        if record["id"] in seen:
            raise ValueError(f"{path}:{line_number} duplicate seed id: {record['id']}")
        seen.add(record["id"])
        records.append(record)
    return records


def _capture_to_dict(capture: MemoryCapture) -> dict[str, Any]:
    return {
        "capture_id": capture.capture_id,
        "kind": capture.kind,
        "text": capture.text,
        "metadata": capture.metadata,
        "agent_memory_id": capture.agent_memory_id,
        "scope": capture.scope.__dict__,
        "created_at": capture.created_at.isoformat(),
    }


# Re-export request models from this module for the use-case API.
__all__ = [
    "DeleteMemoryCaptureRequest",
    "FindSimilarErrorRequest",
    "ListMemoryCapturesRequest",
    "RecallContextRequest",
    "RecordCommandResultRequest",
    "RememberDecisionRequest",
    "SeedMemoryPackRequest",
    "StartCodingSessionRequest",
    "SummarizeSessionRequest",
    "MemoryHealthCheck",
    "StartCodingSession",
    "RecallContext",
    "RememberDecision",
    "RecordCommandResult",
    "FindSimilarError",
    "SummarizeSession",
    "SeedMemoryPack",
    "ListMemoryCaptures",
    "DeleteMemoryCapture",
]
