from __future__ import annotations

import os
import re
from dataclasses import dataclass
from enum import Enum
from typing import Mapping


class ConfigError(ValueError):
    """Raised when Oracle Codex Memory configuration is unsafe or incomplete."""


class RuntimeMode(str, Enum):
    RUNTIME = "runtime"
    ADMIN = "admin"
    DEV = "dev"
    TEST = "test"


class SchemaPolicyName(str, Enum):
    REQUIRE_EXISTING = "REQUIRE_EXISTING"
    CREATE_IF_EMPTY = "CREATE_IF_EMPTY"
    CREATE_IF_NECESSARY = "CREATE_IF_NECESSARY"
    RECREATE = "RECREATE"


class MemoryBackend(str, Enum):
    IN_MEMORY = "in-memory"
    ORACLE = "oracle"


PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9_]*_$")


@dataclass(frozen=True)
class OcmConfig:
    db_user: str | None
    db_password: str | None
    db_dsn: str | None
    backend: MemoryBackend
    user_id: str
    agent_id: str
    table_prefix: str
    agent_memory_prefix: str
    runtime_mode: RuntimeMode
    schema_policy: SchemaPolicyName
    extract_memories: bool
    allow_raw_tool_output: bool
    max_tool_output_chars: int
    default_max_results: int
    llm_model: str | None = None
    llm_api_base: str | None = None
    llm_api_key: str | None = None
    llm_api_type: str | None = None
    embedding_model: str | None = None
    embedding_api_base: str | None = None
    embedding_api_key: str | None = None


def load_config(env: Mapping[str, str] | None = None) -> OcmConfig:
    values = env if env is not None else os.environ
    user_id = _required(values, "OCM_USER_ID")
    runtime_mode = _enum(values.get("OCM_RUNTIME_MODE", "runtime"), RuntimeMode, "OCM_RUNTIME_MODE")
    schema_policy = _enum(
        values.get("OCM_SCHEMA_POLICY", SchemaPolicyName.REQUIRE_EXISTING.value),
        SchemaPolicyName,
        "OCM_SCHEMA_POLICY",
    )
    _validate_schema_policy(runtime_mode, schema_policy)

    table_prefix = values.get("OCM_TABLE_PREFIX", "OCM_")
    agent_memory_prefix = values.get("OCM_AGENT_MEMORY_PREFIX", "OAM_")
    _validate_prefix(table_prefix, "OCM_TABLE_PREFIX")
    _validate_prefix(agent_memory_prefix, "OCM_AGENT_MEMORY_PREFIX")
    db_user = _blank_to_none(values.get("OCM_DB_USER"))
    db_password = _blank_to_none(values.get("OCM_DB_PASSWORD"))
    db_dsn = _blank_to_none(values.get("OCM_DB_DSN"))
    backend = _backend(values, db_user=db_user, db_password=db_password, db_dsn=db_dsn)

    return OcmConfig(
        db_user=db_user,
        db_password=db_password,
        db_dsn=db_dsn,
        backend=backend,
        user_id=user_id,
        agent_id=values.get("OCM_AGENT_ID", "codex"),
        table_prefix=table_prefix,
        agent_memory_prefix=agent_memory_prefix,
        runtime_mode=runtime_mode,
        schema_policy=schema_policy,
        extract_memories=_bool(values.get("OCM_EXTRACT_MEMORIES"), default=False),
        allow_raw_tool_output=_bool(values.get("OCM_ALLOW_RAW_TOOL_OUTPUT"), default=False),
        max_tool_output_chars=_int(values.get("OCM_MAX_TOOL_OUTPUT_CHARS"), default=4000),
        default_max_results=_int(values.get("OCM_DEFAULT_MAX_RESULTS"), default=8),
        llm_model=_blank_to_none(values.get("OCM_LLM_MODEL")),
        llm_api_base=_blank_to_none(values.get("OCM_LLM_API_BASE")),
        llm_api_key=_blank_to_none(values.get("OCM_LLM_API_KEY")),
        llm_api_type=_blank_to_none(values.get("OCM_LLM_API_TYPE")),
        embedding_model=_blank_to_none(values.get("OCM_EMBEDDING_MODEL")),
        embedding_api_base=_blank_to_none(values.get("OCM_EMBEDDING_API_BASE")),
        embedding_api_key=_blank_to_none(values.get("OCM_EMBEDDING_API_KEY")),
    )


def _required(values: Mapping[str, str], name: str) -> str:
    value = _blank_to_none(values.get(name))
    if value is None:
        raise ConfigError(f"{name} is required")
    return value


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _bool(value: str | None, *, default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(value: str | None, *, default: int) -> int:
    if value is None or value == "":
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ConfigError(f"Expected integer value, got {value!r}") from exc
    if parsed <= 0:
        raise ConfigError("Integer configuration values must be positive")
    return parsed


def _enum(value: str, enum_type: type[Enum], name: str):
    normalized = value.strip().upper()
    for candidate in enum_type:
        if candidate.value.upper() == normalized:
            return candidate
    allowed = ", ".join(candidate.value for candidate in enum_type)
    raise ConfigError(f"{name} must be one of: {allowed}")


def _backend(
    values: Mapping[str, str],
    *,
    db_user: str | None,
    db_password: str | None,
    db_dsn: str | None,
) -> MemoryBackend:
    configured = _blank_to_none(values.get("OCM_BACKEND"))
    if configured is not None:
        backend = _enum(configured, MemoryBackend, "OCM_BACKEND")
    else:
        backend = (
            MemoryBackend.ORACLE
            if db_user is not None and db_password is not None and db_dsn is not None
            else MemoryBackend.IN_MEMORY
        )
    if backend is MemoryBackend.ORACLE:
        missing = [
            name
            for name, value in [
                ("OCM_DB_USER", db_user),
                ("OCM_DB_PASSWORD", db_password),
                ("OCM_DB_DSN", db_dsn),
            ]
            if value is None
        ]
        if missing:
            raise ConfigError(f"{', '.join(missing)} required for OCM_BACKEND=oracle")
    return backend


def _validate_prefix(prefix: str, name: str) -> None:
    if not PREFIX_RE.match(prefix):
        raise ConfigError(f"{name} must be uppercase, alphanumeric, and end with '_'")


def _validate_schema_policy(mode: RuntimeMode, policy: SchemaPolicyName) -> None:
    if policy is SchemaPolicyName.RECREATE and mode not in {RuntimeMode.DEV, RuntimeMode.TEST}:
        raise ConfigError("SchemaPolicy.RECREATE is only allowed in dev or test reset commands")
    if mode is RuntimeMode.RUNTIME and policy is not SchemaPolicyName.REQUIRE_EXISTING:
        raise ConfigError("Normal runtime must use SchemaPolicy.REQUIRE_EXISTING")
