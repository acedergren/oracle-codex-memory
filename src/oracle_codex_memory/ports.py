from __future__ import annotations

from typing import Any, Protocol


class AgentMemoryPort(Protocol):
    def health(self) -> dict[str, Any]:
        ...

    def remember(self, *, scope: Any, text: str, kind: str, metadata: dict[str, Any]) -> str:
        ...

    def search(
        self,
        *,
        scope: Any,
        query: str,
        kinds: list[str] | None,
        max_results: int,
    ) -> list[dict[str, Any]]:
        ...

    def delete(self, *, memory_id: str) -> None:
        ...


class CompanionRepositoryPort(Protocol):
    def save_capture(self, capture: Any) -> Any:
        ...

    def list_captures(self, *, thread_id: str | None = None, kind: str | None = None) -> list[Any]:
        ...

    def delete_capture(self, *, capture_id: str) -> Any | None:
        ...

    def save_tool_output_ref(self, ref: Any) -> Any:
        ...

    def get_seed_run(self, *, pack_id: str, checksum: str) -> Any | None:
        ...

    def save_seed_run(self, run: Any) -> Any:
        ...

    def audit(self, event: Any) -> None:
        ...
