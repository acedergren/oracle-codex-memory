from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import typer

from oracle_codex_memory.config import ConfigError, OcmConfig, RuntimeMode, SchemaPolicyName, load_config
from oracle_codex_memory.mcp_server import main as run_mcp_server
from oracle_codex_memory.migrations import MigrationRunner, companion_schema_sql, drop_schema_sql
from oracle_codex_memory.registry import build_default_registry
from oracle_codex_memory.use_cases import ListMemoryCapturesRequest, SeedMemoryPackRequest


app = typer.Typer(help="Oracle Codex Memory control plane.")


@app.command("init-db")
def init_db(apply: bool = typer.Option(False, "--apply")) -> None:
    """Print or apply bootstrap SQL for the OCM companion schema."""
    env = dict(os.environ)
    env.setdefault("OCM_USER_ID", "bootstrap")
    env["OCM_RUNTIME_MODE"] = RuntimeMode.ADMIN.value
    config = load_config(env)
    statements = companion_schema_sql(table_prefix=config.table_prefix)
    if not apply:
        typer.echo("\n;\n".join(statements) + ";")
        return
    _apply_statements(config, statements)
    typer.echo(f"Applied {len(statements)} companion schema statements.")


@app.command("migrate")
def migrate() -> None:
    """Apply OCM companion schema migrations."""
    config = load_config()
    if config.runtime_mode is not RuntimeMode.ADMIN:
        typer.echo("migrate requires OCM_RUNTIME_MODE=admin", err=True)
        raise typer.Exit(2)
    statements = companion_schema_sql(table_prefix=config.table_prefix)
    _apply_statements(config, statements)
    typer.echo(f"Applied {len(statements)} companion schema statements.")


@app.command("reset-dev-db")
def reset_dev_db() -> None:
    """Drop and recreate the OCM companion schema for local development only."""
    config = load_config()
    if (
        config.runtime_mode is not RuntimeMode.DEV
        or config.schema_policy is not SchemaPolicyName.RECREATE
    ):
        typer.echo(
            "reset-dev-db requires OCM_RUNTIME_MODE=dev and OCM_SCHEMA_POLICY=RECREATE",
            err=True,
        )
        raise typer.Exit(2)
    _apply_statements(config, drop_schema_sql(table_prefix=config.table_prefix))
    _apply_statements(config, companion_schema_sql(table_prefix=config.table_prefix))
    typer.echo("Reset local dev schema.")


@app.command("seed")
def seed(
    pack_path: Path = typer.Argument(..., exists=True, readable=True),
    thread_id: str = typer.Option(..., "--thread-id"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Seed a memory pack with checksum idempotency."""
    registry = build_default_registry(load_config())
    result = registry.seed_memory_pack(
        SeedMemoryPackRequest(thread_id=thread_id, pack_path=pack_path, dry_run=dry_run)
    )
    typer.echo(json.dumps(result.model_dump(mode="json"), indent=2))


@app.command("health")
def health() -> None:
    """Run a lightweight sidecar health check."""
    try:
        registry = build_default_registry(load_config())
        typer.echo(json.dumps(registry.memory_health_check(), indent=2))
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2)


@app.command("mcp")
def mcp() -> None:
    """Start the FastMCP stdio sidecar."""
    run_mcp_server()


@app.command("inspect")
def inspect(
    thread_id: Optional[str] = typer.Option(None, "--thread-id"),
    kind: Optional[str] = typer.Option(None, "--kind"),
) -> None:
    """Inspect locally available capture metadata."""
    registry = build_default_registry(load_config())
    result = registry.list_memory_captures(ListMemoryCapturesRequest(thread_id=thread_id, kind=kind))
    typer.echo(json.dumps(result, indent=2))


def open_oracle_connection(config: OcmConfig):
    if not (config.db_user and config.db_password and config.db_dsn):
        raise ConfigError("OCM_DB_USER, OCM_DB_PASSWORD, and OCM_DB_DSN are required")
    import oracledb

    return oracledb.connect(
        user=config.db_user,
        password=config.db_password,
        dsn=config.db_dsn,
    )


def _apply_statements(config: OcmConfig, statements: list[str]) -> None:
    try:
        connection = open_oracle_connection(config)
        MigrationRunner(connection).apply(statements)
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2)


if __name__ == "__main__":
    app()
