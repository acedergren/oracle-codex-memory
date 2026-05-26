from __future__ import annotations

from oracle_codex_memory.config import OcmConfig
from oracle_codex_memory.models import MemoryScope


def build_scope(
    config: OcmConfig,
    *,
    thread_id: str,
    caller_user_id: str | None = None,
) -> MemoryScope:
    del caller_user_id
    return MemoryScope(
        user_id=config.user_id,
        agent_id=config.agent_id,
        thread_id=thread_id,
    )
