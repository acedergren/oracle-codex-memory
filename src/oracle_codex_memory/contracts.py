from __future__ import annotations

from pathlib import Path
from typing import Any

from oracle_codex_memory.compat import BaseModel, ConfigDict, Field


class OcmModel(BaseModel):
    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)


class StartCodingSessionRequest(OcmModel):
    workspace_path: str
    thread_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class RecallContextRequest(OcmModel):
    thread_id: str
    query: str
    kinds: list[str] | None = None
    max_results: int | None = None
    user_id: str | None = None


class RememberDecisionRequest(OcmModel):
    thread_id: str
    decision: str
    rationale: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class RecordCommandResultRequest(OcmModel):
    thread_id: str
    command: str
    exit_code: int
    output: str
    summary: str
    raw_log_opt_in: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class FindSimilarErrorRequest(OcmModel):
    thread_id: str
    error_text: str
    max_results: int | None = None
    user_id: str | None = None


class SummarizeSessionRequest(OcmModel):
    thread_id: str
    summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class SeedMemoryPackRequest(OcmModel):
    thread_id: str
    pack_path: Path
    dry_run: bool = False
    user_id: str | None = None


class ListMemoryCapturesRequest(OcmModel):
    thread_id: str | None = None
    kind: str | None = None


class DeleteMemoryCaptureRequest(OcmModel):
    capture_id: str


class CaptureResult(OcmModel):
    capture_id: str
    agent_memory_id: str | None = None


class ToolOutputResult(CaptureResult):
    tool_output_ref_id: str
    truncated: bool


class SeedMemoryPackResult(OcmModel):
    pack_id: str
    checksum: str
    records_seen: int
    would_write: int = 0
    written: int = 0
    skipped: bool = False
    dry_run: bool = False
