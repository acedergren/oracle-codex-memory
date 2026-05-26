from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class InMemoryAgentMemory:
    writes: list[dict[str, Any]] = field(default_factory=list)

    def health(self) -> dict[str, Any]:
        return {"ok": True, "backend": "in-memory"}

    def remember(self, *, scope: Any, text: str, kind: str, metadata: dict[str, Any]) -> str:
        memory_id = f"mem-{len(self.writes) + 1}"
        self.writes.append(
            {
                "id": memory_id,
                "scope": scope,
                "text": text,
                "kind": kind,
                "metadata": metadata,
            }
        )
        return memory_id

    def search(
        self,
        *,
        scope: Any,
        query: str,
        kinds: list[str] | None,
        max_results: int,
    ) -> list[dict[str, Any]]:
        matches = []
        query_lower = query.lower()
        for write in self.writes:
            if write["scope"] != scope:
                continue
            if kinds is not None and write["kind"] not in kinds:
                continue
            if query_lower not in write["text"].lower():
                continue
            matches.append(
                {
                    "memory_id": write["id"],
                    "text": write["text"],
                    "kind": write["kind"],
                    "score": 1.0,
                    "metadata": write["metadata"],
                }
            )
        return matches[:max_results]

    def delete(self, *, memory_id: str) -> None:
        self.writes = [write for write in self.writes if write["id"] != memory_id]
