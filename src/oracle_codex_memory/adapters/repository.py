from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class InMemoryCompanionRepository:
    captures: list[Any] = field(default_factory=list)
    tool_outputs: list[Any] = field(default_factory=list)
    seed_runs: dict[tuple[str, str], Any] = field(default_factory=dict)
    audits: list[Any] = field(default_factory=list)

    def save_capture(self, capture: Any) -> Any:
        self.captures.append(capture)
        return capture

    def list_captures(self, *, thread_id: str | None = None, kind: str | None = None) -> list[Any]:
        return [
            capture
            for capture in self.captures
            if (thread_id is None or capture.scope.thread_id == thread_id)
            and (kind is None or capture.kind == kind)
        ]

    def delete_capture(self, *, capture_id: str) -> Any | None:
        for index, capture in enumerate(self.captures):
            if capture.capture_id == capture_id:
                return self.captures.pop(index)
        return None

    def save_tool_output_ref(self, ref: Any) -> Any:
        self.tool_outputs.append(ref)
        return ref

    def get_seed_run(self, *, pack_id: str, checksum: str) -> Any | None:
        return self.seed_runs.get((pack_id, checksum))

    def save_seed_run(self, run: Any) -> Any:
        self.seed_runs[(run.pack_id, run.checksum)] = run
        return run

    def audit(self, event: Any) -> None:
        self.audits.append(event)

    def health(self) -> dict[str, Any]:
        return {"ok": True, "schema": "in-memory"}
