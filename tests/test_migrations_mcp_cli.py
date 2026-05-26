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


def test_mcp_handler_returns_clear_invalid_request_without_payload_secret() -> None:
    from oracle_codex_memory.mcp_server import build_tool_handlers

    class Registry:
        def remember_decision(self, payload):
            raise AssertionError("handler should not call use case with invalid payload")

    handlers = build_tool_handlers(use_cases=Registry())

    result = handlers["remember_decision"](
        {"thread_id": "thread-1", "api_key": "sk-do-not-leak"}
    )

    assert result["error"]["code"] == "invalid_request"
    assert "decision" in result["error"]["message"]
    assert "sk-do-not-leak" not in str(result)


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


def test_cli_init_db_prints_sql_without_apply() -> None:
    from typer.testing import CliRunner

    from oracle_codex_memory.cli import app

    result = CliRunner().invoke(app, ["init-db"])

    assert result.exit_code == 0
    assert "CREATE TABLE OCM_WORKSPACE" in result.output
    assert "DROP TABLE" not in result.output


def test_cli_init_db_apply_uses_admin_policy(monkeypatch) -> None:
    from typer.testing import CliRunner

    import oracle_codex_memory.cli as cli
    from oracle_codex_memory.cli import app

    applied: list[str] = []

    class FakeRunner:
        def __init__(self, connection):
            assert connection == "connection"

        def apply(self, statements):
            applied.extend(statements)

    monkeypatch.setattr(cli, "open_oracle_connection", lambda config: "connection")
    monkeypatch.setattr(cli, "MigrationRunner", FakeRunner)

    result = CliRunner().invoke(
        app,
        ["init-db", "--apply"],
        env={
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        },
    )

    assert result.exit_code == 0
    assert "Applied" in result.output
    assert any("CREATE TABLE OCM_WORKSPACE" in statement for statement in applied)


def test_cli_migrate_requires_admin_mode() -> None:
    from typer.testing import CliRunner

    from oracle_codex_memory.cli import app

    result = CliRunner().invoke(
        app,
        ["migrate"],
        env={
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        },
    )

    assert result.exit_code == 2
    assert "OCM_RUNTIME_MODE=admin" in result.output


def test_cli_migrate_applies_schema_in_admin_mode(monkeypatch) -> None:
    from typer.testing import CliRunner

    import oracle_codex_memory.cli as cli
    from oracle_codex_memory.cli import app

    applied: list[str] = []

    class FakeRunner:
        def __init__(self, connection):
            assert connection == "connection"

        def apply(self, statements):
            applied.extend(statements)

    monkeypatch.setattr(cli, "open_oracle_connection", lambda config: "connection")
    monkeypatch.setattr(cli, "MigrationRunner", FakeRunner)

    result = CliRunner().invoke(
        app,
        ["migrate"],
        env={
            "OCM_RUNTIME_MODE": "admin",
            "OCM_SCHEMA_POLICY": "CREATE_IF_NECESSARY",
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        },
    )

    assert result.exit_code == 0
    assert "Applied" in result.output
    assert any("CREATE TABLE OCM_WORKSPACE" in statement for statement in applied)


def test_cli_reset_dev_db_requires_dev_recreate() -> None:
    from typer.testing import CliRunner

    from oracle_codex_memory.cli import app

    result = CliRunner().invoke(
        app,
        ["reset-dev-db"],
        env={
            "OCM_RUNTIME_MODE": "admin",
            "OCM_SCHEMA_POLICY": "CREATE_IF_NECESSARY",
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        },
    )

    assert result.exit_code == 2
    assert "OCM_RUNTIME_MODE=dev" in result.output


def test_cli_reset_dev_db_drops_then_recreates(monkeypatch) -> None:
    from typer.testing import CliRunner

    import oracle_codex_memory.cli as cli
    from oracle_codex_memory.cli import app

    applied_batches: list[list[str]] = []

    class FakeRunner:
        def __init__(self, connection):
            assert connection == "connection"

        def apply(self, statements):
            applied_batches.append(list(statements))

    monkeypatch.setattr(cli, "open_oracle_connection", lambda config: "connection")
    monkeypatch.setattr(cli, "MigrationRunner", FakeRunner)

    result = CliRunner().invoke(
        app,
        ["reset-dev-db"],
        env={
            "OCM_RUNTIME_MODE": "dev",
            "OCM_SCHEMA_POLICY": "RECREATE",
            "OCM_USER_ID": "alice",
            "OCM_DB_USER": "ocm",
            "OCM_DB_PASSWORD": "secret",
            "OCM_DB_DSN": "localhost:1521/FREEPDB1",
        },
    )

    assert result.exit_code == 0
    assert "Reset local dev schema" in result.output
    assert "DROP TABLE OCM_AUDIT_EVENT" in applied_batches[0][0]
    assert any("CREATE TABLE OCM_WORKSPACE" in statement for statement in applied_batches[1])
