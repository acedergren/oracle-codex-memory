from __future__ import annotations

from oracle_codex_memory.adapters.memory import InMemoryAgentMemory
from oracle_codex_memory.adapters.oracle_agent_memory import OracleAgentMemoryAdapter
from oracle_codex_memory.adapters.oracle_repository import OracleCompanionRepository
from oracle_codex_memory.adapters.repository import InMemoryCompanionRepository
from oracle_codex_memory.config import MemoryBackend, OcmConfig, load_config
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
        memory_status = MemoryHealthCheck(memory=self.memory).run()
        companion_status = (
            self.repository.health()
            if hasattr(self.repository, "health")
            else {"ok": True, "schema": "not_checked"}
        )
        return {
            "ok": bool(memory_status.get("ok", False)) and bool(companion_status.get("ok", False)),
            "backend": self.config.backend.value,
            "agent_memory": memory_status,
            "companion_schema": companion_status,
            "scope": {"user_id": self.config.user_id, "agent_id": self.config.agent_id},
            "policy": {
                "schema_policy": self.config.schema_policy.value,
                "extract_memories": self.config.extract_memories,
                "allow_raw_tool_output": self.config.allow_raw_tool_output,
                "max_tool_output_chars": self.config.max_tool_output_chars,
            },
        }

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
    if resolved_config.backend is MemoryBackend.ORACLE:
        return UseCaseRegistry(
            config=resolved_config,
            memory=OracleAgentMemoryAdapter.from_config(resolved_config),
            repository=OracleCompanionRepository(
                connection=open_oracle_connection(resolved_config),
                table_prefix=resolved_config.table_prefix,
            ),
        )
    return UseCaseRegistry(
        config=resolved_config,
        memory=InMemoryAgentMemory(),
        repository=InMemoryCompanionRepository(),
    )


def open_oracle_connection(config: OcmConfig):
    if not (config.db_user and config.db_password and config.db_dsn):
        raise ValueError("OCM_DB_USER, OCM_DB_PASSWORD, and OCM_DB_DSN are required")
    import oracledb

    return oracledb.connect(
        user=config.db_user,
        password=config.db_password,
        dsn=config.db_dsn,
    )
