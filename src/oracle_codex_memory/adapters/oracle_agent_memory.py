from __future__ import annotations

from typing import Any

from oracle_codex_memory.config import OcmConfig, SchemaPolicyName


class OracleAgentMemoryAdapter:
    """Thin adapter around Oracle Agent Memory.

    The import and connection setup are intentionally lazy so unit tests and
    plugin metadata can load without a local Oracle client or database.
    """

    def __init__(self, agent_memory: Any):
        self.agent_memory = agent_memory

    @classmethod
    def from_config(cls, config: OcmConfig) -> "OracleAgentMemoryAdapter":
        if not (config.db_user and config.db_password and config.db_dsn):
            raise ValueError("OCM_DB_USER, OCM_DB_PASSWORD, and OCM_DB_DSN are required")

        import oracledb
        from oracleagentmemory.core import OracleAgentMemory, SchemaPolicy
        from oracleagentmemory.core.embedders.embedder import Embedder
        from oracleagentmemory.core.llms.llm import Llm

        db_pool = oracledb.SessionPool(
            user=config.db_user,
            password=config.db_password,
            dsn=config.db_dsn,
            min=1,
            max=4,
            increment=1,
            homogeneous=True,
        )
        embedder = Embedder(
            model=config.embedding_model,
            api_base=config.embedding_api_base,
            api_key=config.embedding_api_key,
        )
        llm = Llm(
            model=config.llm_model,
            api_base=config.llm_api_base,
            api_key=config.llm_api_key,
            api_type=config.llm_api_type,
        )
        policy = getattr(SchemaPolicy, _schema_policy_name(config.schema_policy))
        return cls(
            OracleAgentMemory(
                connection=db_pool,
                embedder=embedder,
                llm=llm,
                schema_policy=policy,
                table_name_prefix=config.agent_memory_prefix,
                extract_memories=config.extract_memories,
            )
        )

    def health(self) -> dict[str, Any]:
        return {"ok": True, "backend": "oracle-agent-memory"}

    def remember(self, *, scope: Any, text: str, kind: str, metadata: dict[str, Any]) -> str:
        memory_id = self.agent_memory.add_memory(
            text,
            user_id=scope.user_id,
            agent_id=scope.agent_id,
            thread_id=scope.thread_id,
            record_type=kind,
            metadata={"kind": kind, **metadata},
        )
        return str(memory_id)

    def search(
        self,
        *,
        scope: Any,
        query: str,
        kinds: list[str] | None,
        max_results: int,
    ) -> list[dict[str, Any]]:
        kwargs: dict[str, Any] = {
            "user_id": scope.user_id,
            "agent_id": scope.agent_id,
            "thread_id": scope.thread_id,
            "exact_user_match": True,
            "exact_agent_match": True,
            "exact_thread_match": True,
            "max_results": max_results,
        }
        if kinds:
            kwargs["record_types"] = kinds
        results = self.agent_memory.search(query, **kwargs)
        return [
            {
                "memory_id": str(_first_attr(result, "memory_id", "id", default="")),
                "text": str(_first_attr(result, "content", "text", default=result)),
                "score": _first_attr(result, "score", default=None),
                "metadata": _first_attr(result, "metadata", default={}),
            }
            for result in results
        ]

    def delete(self, *, memory_id: str) -> None:
        self.agent_memory.delete_memory(memory_id)


def _first_attr(value: Any, *names: str, default: Any) -> Any:
    for name in names:
        if hasattr(value, name):
            return getattr(value, name)
    if isinstance(value, dict):
        for name in names:
            if name in value:
                return value[name]
    return default


def _schema_policy_name(policy: SchemaPolicyName) -> str:
    return policy.name
