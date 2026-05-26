from __future__ import annotations


def test_companion_schema_contains_required_tables_without_oam_foreign_keys() -> None:
    from oracle_codex_memory.migrations import companion_schema_sql

    sql = "\n".join(companion_schema_sql(table_prefix="OCM_"))

    for table in [
        "OCM_WORKSPACE",
        "OCM_SESSION",
        "OCM_MEMORY_CAPTURE",
        "OCM_SOURCE_REF",
        "OCM_TOOL_OUTPUT_REF",
        "OCM_SEED_PACK",
        "OCM_SEED_RUN",
        "OCM_AUDIT_EVENT",
    ]:
        assert table in sql

    assert "FOREIGN KEY" in sql
    assert "REFERENCES OAM_" not in sql
    assert "AGENT_MEMORY_ID" in sql


def test_mcp_tool_handlers_expose_stable_v1_surface() -> None:
    from oracle_codex_memory.mcp_server import build_tool_handlers

    handlers = build_tool_handlers(use_cases=object())

    assert {
        "memory_health_check",
        "start_coding_session",
        "recall_context",
        "remember_decision",
        "record_command_result",
        "find_similar_error",
        "summarize_session",
        "seed_memory_pack",
        "list_memory_captures",
        "delete_memory_capture",
    }.issubset(handlers)


def test_mcp_remember_decision_handler_returns_json_dict() -> None:
    from oracle_codex_memory.mcp_server import build_tool_handlers

    class Registry:
        def remember_decision(self, payload):
            assert payload.user_id == "mallory"
            return {"capture_id": "cap-1", "agent_memory_id": "am-1"}

    handlers = build_tool_handlers(use_cases=Registry())

    result = handlers["remember_decision"](
        {
            "thread_id": "session-1",
            "decision": "Keep user scope configured server-side.",
            "user_id": "mallory",
        }
    )

    assert result == {"capture_id": "cap-1", "agent_memory_id": "am-1"}


def test_cli_declares_required_commands() -> None:
    from typer.testing import CliRunner

    from oracle_codex_memory.cli import app

    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0
    for command in ["init-db", "migrate", "seed", "health", "mcp", "inspect"]:
        assert command in result.output


def test_cli_inspect_runs_with_configured_user_scope() -> None:
    from typer.testing import CliRunner

    from oracle_codex_memory.cli import app

    result = CliRunner().invoke(app, ["inspect"], env={"OCM_USER_ID": "alice"})

    assert result.exit_code == 0
    assert '"captures": []' in result.output
