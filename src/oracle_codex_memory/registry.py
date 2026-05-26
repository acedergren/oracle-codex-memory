from __future__ import annotations

from oracle_codex_memory.adapters.memory import InMemoryAgentMemory
from oracle_codex_memory.adapters.repository import InMemoryCompanionRepository
from oracle_codex_memory.config import OcmConfig, load_config
from oracle_codex_memory.ports import AgentMemoryPort, CompanionRepositoryPort
from oracle_codex_memory.use_cases import (
    DeleteMemoryCapture,
    DeleteMemoryCaptureRequest,
    FindSimilarError,
    FindSimilarErrorRequest,
    ListMemoryCaptures,
    ListMemoryCapturesRequest,
    MemoryHealthCheck,
    RecallContext,
    RecallContextRequest,
    RecordCommandResult,
    RecordCommandResultRequest,
    RememberDecision,
    RememberDecisionRequest,
    SeedMemoryPack,
    SeedMemoryPackRequest,
    StartCodingSession,
    StartCodingSessionRequest,
    SummarizeSession,
    SummarizeSessionRequest,
)


class UseCaseRegistry:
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

    def memory_health_check(self) -> dict:
        return MemoryHealthCheck(memory=self.memory).run()

    def start_coding_session(self, request: StartCodingSessionRequest):
        return StartCodingSession(config=self.config, repository=self.repository).run(request)

    def recall_context(self, request: RecallContextRequest):
        return RecallContext(config=self.config, memory=self.memory).run(request)

    def remember_decision(self, request: RememberDecisionRequest):
        return RememberDecision(config=self.config, memory=self.memory, repository=self.repository).run(request)

    def record_command_result(self, request: RecordCommandResultRequest):
        return RecordCommandResult(config=self.config, memory=self.memory, repository=self.repository).run(request)

    def find_similar_error(self, request: FindSimilarErrorRequest):
        return FindSimilarError(config=self.config, memory=self.memory).run(request)

    def summarize_session(self, request: SummarizeSessionRequest):
        return SummarizeSession(config=self.config, memory=self.memory, repository=self.repository).run(request)

    def seed_memory_pack(self, request: SeedMemoryPackRequest):
        return SeedMemoryPack(config=self.config, memory=self.memory, repository=self.repository).run(request)

    def list_memory_captures(self, request: ListMemoryCapturesRequest):
        return ListMemoryCaptures(repository=self.repository).run(request)

    def delete_memory_capture(self, request: DeleteMemoryCaptureRequest):
        return DeleteMemoryCapture(memory=self.memory, repository=self.repository).run(request)


def build_default_registry(config: OcmConfig | None = None) -> UseCaseRegistry:
    resolved_config = config or load_config()
    return UseCaseRegistry(
        config=resolved_config,
        memory=InMemoryAgentMemory(),
        repository=InMemoryCompanionRepository(),
    )
