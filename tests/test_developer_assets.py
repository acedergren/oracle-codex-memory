from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_local_oracle_script_supports_required_commands_and_runtime_detection() -> None:
    script = ROOT / "scripts" / "local-oracle-free.sh"

    text = script.read_text(encoding="utf-8")

    assert "start|stop|status|logs" in text
    assert "podman" in text
    assert "docker" in text
    assert "container-registry.oracle.com/database/free:latest-lite" in text
    assert "FREEPDB1" in text


def test_local_user_sql_creates_ocm_user_and_tablespace() -> None:
    sql = (ROOT / "scripts" / "create-local-user.sql").read_text(encoding="utf-8")

    assert "CREATE TABLESPACE ocm_ts" in sql
    assert "CREATE USER ocm" in sql
    assert "GRANT CREATE SESSION" in sql
    assert "ALTER USER ocm QUOTA UNLIMITED ON ocm_ts" in sql


def test_env_example_documents_local_v1_variables() -> None:
    env = (ROOT / ".env.example").read_text(encoding="utf-8")

    for name in [
        "OCM_BACKEND=oracle",
        "OCM_DB_USER=ocm",
        "OCM_DB_DSN=localhost:1521/FREEPDB1",
        "OCM_USER_ID=",
        "OCM_AGENT_ID=codex",
        "OCM_LLM_MODEL=",
        "OCM_EMBEDDING_MODEL=",
    ]:
        assert name in env
    assert "CHANGE_ME" in env


def test_quickstart_includes_local_v1_smoke_path() -> None:
    quickstart = (ROOT / "docs" / "user-guide" / "quickstart.md").read_text(encoding="utf-8")

    for command in [
        "scripts/local-oracle-free.sh start",
        "scripts/create-local-user.sql",
        "oracle-codex-memory init-db --apply",
        "oracle-codex-memory migrate",
        "oracle-codex-memory seed",
        "oracle-codex-memory health",
    ]:
        assert command in quickstart
