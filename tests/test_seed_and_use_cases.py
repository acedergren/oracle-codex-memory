from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def base_env() -> dict[str, str]:
    return {
        "OCM_DB_USER": "ocm_user",
        "OCM_DB_PASSWORD": "secret-password",
        "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        "OCM_USER_ID": "alice",
    }


@dataclass
class FakeMemory:
    writes: list[dict[str, Any]] = field(default_factory=list)
    searches: list[dict[str, Any]] = field(default_factory=list)

    def health(self) -> dict[str, Any]:
        return {"ok": True, "backend": "fake"}

    def remember(self, *, scope: Any, text: str, kind: str, metadata: dict[str, Any]) -> str:
        memory_id = f"am-{len(self.writes) + 1}"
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
        self.searches.append(
            {
                "scope": scope,
                "query": query,
                "kinds": kinds,
                "max_results": max_results,
            }
        )
        return [{"memory_id": "am-1", "text": "remembered", "score": 0.9}]

    def delete(self, *, memory_id: str) -> None:
        self.writes = [write for write in self.writes if write["id"] != memory_id]


@dataclass
class FakeRepository:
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


def test_remember_decision_persists_capture_and_memory_with_fixed_scope() -> None:
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.use_cases import RememberDecision, RememberDecisionRequest

    memory = FakeMemory()
    repo = FakeRepository()
    use_case = RememberDecision(config=load_config(base_env()), memory=memory, repository=repo)

    result = use_case.run(
        RememberDecisionRequest(
            thread_id="repo-a-session",
            decision="Use curated memory writes only in v1.",
            rationale="Avoid retaining unreviewed chain output.",
            tags=["security", "v1"],
            user_id="mallory",
        )
    )

    assert result.capture_id
    assert result.agent_memory_id == "am-1"
    assert repo.captures[0].scope.user_id == "alice"
    assert repo.captures[0].scope.agent_id == "codex"
    assert repo.captures[0].kind == "decision"
    assert memory.writes[0]["metadata"]["rationale"] == "Avoid retaining unreviewed chain output."


def test_record_command_result_stores_redacted_compact_reference() -> None:
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.use_cases import RecordCommandResult, RecordCommandResultRequest

    memory = FakeMemory()
    repo = FakeRepository()
    use_case = RecordCommandResult(config=load_config(base_env()), memory=memory, repository=repo)

    result = use_case.run(
        RecordCommandResultRequest(
            thread_id="repo-a-session",
            command="pytest",
            exit_code=1,
            output="TOKEN=secret-value\nFAILED tests/test_example.py::test_demo",
            summary="Pytest failed in demo test.",
        )
    )

    assert result.tool_output_ref_id
    assert "secret-value" not in repo.tool_outputs[0].text
    assert repo.captures[0].kind == "command_result"
    assert memory.writes[0]["kind"] == "command_result"


def test_seed_pack_dry_run_and_checksum_idempotency(tmp_path: Path) -> None:
    from oracle_codex_memory.config import load_config
    from oracle_codex_memory.use_cases import SeedMemoryPack, SeedMemoryPackRequest

    seed_pack = tmp_path / "oracle-defaults.jsonl"
    seed_pack.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "decision-curated-writes",
                        "kind": "decision",
                        "text": "Curated writes only in v1.",
                        "metadata": {"source": "architecture"},
                    }
                ),
                json.dumps(
                    {
                        "id": "command-local-db",
                        "kind": "command_fix",
                        "text": "Use FREEPDB1 for local Oracle Free Lite.",
                    }
                ),
            ]
        ),
        encoding="utf-8",
    )

    memory = FakeMemory()
    repo = FakeRepository()
    use_case = SeedMemoryPack(config=load_config(base_env()), memory=memory, repository=repo)

    dry_run = use_case.run(
        SeedMemoryPackRequest(thread_id="repo-a-session", pack_path=seed_pack, dry_run=True)
    )
    first_run = use_case.run(
        SeedMemoryPackRequest(thread_id="repo-a-session", pack_path=seed_pack, dry_run=False)
    )
    second_run = use_case.run(
        SeedMemoryPackRequest(thread_id="repo-a-session", pack_path=seed_pack, dry_run=False)
    )

    assert dry_run.would_write == 2
    assert len(memory.writes) == 2
    assert first_run.written == 2
    assert second_run.skipped is True
    assert second_run.written == 0


def test_delete_memory_capture_audits_deleted_capture() -> None:
    from oracle_codex_memory.models import MemoryCapture, MemoryScope
    from oracle_codex_memory.use_cases import DeleteMemoryCapture, DeleteMemoryCaptureRequest

    memory = FakeMemory()
    repo = FakeRepository()
    repo.save_capture(
        MemoryCapture(
            capture_id="cap-1",
            scope=MemoryScope(user_id="alice", agent_id="codex", thread_id="thread-1"),
            kind="decision",
            text="Use curated writes only.",
            agent_memory_id="am-1",
        )
    )

    result = DeleteMemoryCapture(memory=memory, repository=repo).run(
        DeleteMemoryCaptureRequest(capture_id="cap-1")
    )

    assert result == {"deleted": True, "capture_id": "cap-1"}
    assert repo.audits[-1].event_type == "delete_memory_capture"
    assert repo.audits[-1].scope.thread_id == "thread-1"
    assert repo.audits[-1].metadata == {"capture_id": "cap-1", "agent_memory_id": "am-1"}
