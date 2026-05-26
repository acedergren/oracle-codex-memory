from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class MemoryScope:
    user_id: str
    agent_id: str
    thread_id: str


@dataclass
class MemoryCapture:
    scope: MemoryScope
    kind: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    agent_memory_id: str | None = None
    capture_id: str = field(default_factory=lambda: new_id("cap"))
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class ToolOutputRef:
    scope: MemoryScope
    command: str
    exit_code: int
    text: str
    original_sha256: str
    truncated: bool
    ref_id: str = field(default_factory=lambda: new_id("tool"))
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class SeedRun:
    pack_id: str
    checksum: str
    records_seen: int
    records_written: int
    dry_run: bool
    run_id: str = field(default_factory=lambda: new_id("seedrun"))
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class AuditEvent:
    event_type: str
    scope: MemoryScope | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: new_id("audit"))
    created_at: datetime = field(default_factory=utc_now)
