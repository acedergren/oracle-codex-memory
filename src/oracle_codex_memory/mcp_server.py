from __future__ import annotations

from typing import Any, Callable

from oracle_codex_memory.contracts import (
    DeleteMemoryCaptureRequest,
    FindSimilarErrorRequest,
    ListMemoryCapturesRequest,
    RecallContextRequest,
    RecordCommandResultRequest,
    RememberDecisionRequest,
    SeedMemoryPackRequest,
    StartCodingSessionRequest,
    SummarizeSessionRequest,
)
from oracle_codex_memory.registry import UseCaseRegistry, build_default_registry


Handler = Callable[[dict[str, Any]], dict[str, Any]]


def build_tool_handlers(*, use_cases: Any) -> dict[str, Callable[..., dict[str, Any]]]:
    return {
        "memory_health_check": lambda payload=None: _dump(use_cases.memory_health_check())
        if hasattr(use_cases, "memory_health_check")
        else {"ok": True},
        "start_coding_session": lambda payload: _call(
            use_cases, "start_coding_session", StartCodingSessionRequest, payload
        ),
        "recall_context": lambda payload: _call(use_cases, "recall_context", RecallContextRequest, payload),
        "remember_decision": lambda payload: _call(
            use_cases, "remember_decision", RememberDecisionRequest, payload
        ),
        "record_command_result": lambda payload: _call(
            use_cases, "record_command_result", RecordCommandResultRequest, payload
        ),
        "find_similar_error": lambda payload: _call(
            use_cases, "find_similar_error", FindSimilarErrorRequest, payload
        ),
        "summarize_session": lambda payload: _call(
            use_cases, "summarize_session", SummarizeSessionRequest, payload
        ),
        "seed_memory_pack": lambda payload: _call(use_cases, "seed_memory_pack", SeedMemoryPackRequest, payload),
        "list_memory_captures": lambda payload: _call(
            use_cases, "list_memory_captures", ListMemoryCapturesRequest, payload
        ),
        "delete_memory_capture": lambda payload: _call(
            use_cases, "delete_memory_capture", DeleteMemoryCaptureRequest, payload
        ),
    }


def create_mcp_server(registry: UseCaseRegistry | None = None):
    from mcp.server.fastmcp import FastMCP

    resolved_registry = registry or build_default_registry()
    handlers = build_tool_handlers(use_cases=resolved_registry)
    server = FastMCP(name="oracle-codex-memory")

    @server.tool()
    def memory_health_check() -> dict[str, Any]:
        return handlers["memory_health_check"]()

    @server.tool()
    def start_coding_session(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["start_coding_session"](payload)

    @server.tool()
    def recall_context(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["recall_context"](payload)

    @server.tool()
    def remember_decision(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["remember_decision"](payload)

    @server.tool()
    def record_command_result(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["record_command_result"](payload)

    @server.tool()
    def find_similar_error(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["find_similar_error"](payload)

    @server.tool()
    def summarize_session(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["summarize_session"](payload)

    @server.tool()
    def seed_memory_pack(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["seed_memory_pack"](payload)

    @server.tool()
    def list_memory_captures(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["list_memory_captures"](payload)

    @server.tool()
    def delete_memory_capture(payload: dict[str, Any]) -> dict[str, Any]:
        return handlers["delete_memory_capture"](payload)

    return server


def main() -> None:
    create_mcp_server().run()


def _call(use_cases: Any, method_name: str, request_type: type, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        request = payload if isinstance(payload, request_type) else request_type(**(payload or {}))
    except Exception as exc:
        return {
            "error": {
                "code": "invalid_request",
                "message": _safe_validation_message(exc),
            }
        }
    result = getattr(use_cases, method_name)(request)
    return _dump(result)


def _dump(result: Any) -> dict[str, Any]:
    if isinstance(result, dict):
        return result
    if hasattr(result, "model_dump"):
        return result.model_dump(mode="json")
    if hasattr(result, "__dict__"):
        return dict(result.__dict__)
    return {"result": result}


def _safe_validation_message(exc: Exception) -> str:
    if hasattr(exc, "errors"):
        try:
            errors = exc.errors()
        except Exception:
            errors = []
        if errors:
            first = errors[0]
            location = first.get("loc") or ()
            field = ".".join(str(part) for part in location)
            error_type = first.get("type")
            if field and error_type == "missing":
                return f"Missing required field: {field}"
            if field:
                return f"Invalid field: {field}"
    message = str(exc).splitlines()[0] if str(exc) else exc.__class__.__name__
    secret_words = ("api_key", "password", "token", "secret", "authorization")
    for word in secret_words:
        if word in message.lower():
            return "Invalid request payload"
    return message


if __name__ == "__main__":
    main()
