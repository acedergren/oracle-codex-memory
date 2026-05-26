# Local Oracle AI Database Free

This profile uses Oracle AI Database Free Lite for local development.

## Start The Container

```bash
export ORACLE_PWD='<strong-system-password>'
docker volume create OracleDBData
docker run -d \
  --name oracle-free-lite \
  -p 1521:1521 \
  -e ORACLE_PWD="$ORACLE_PWD" \
  -v OracleDBData:/opt/oracle/oradata \
  container-registry.oracle.com/database/free:latest-lite
```

Podman uses the same image and volume mapping:

```bash
podman volume create OracleDBData
podman run -d \
  --name oracle-free-lite \
  -p 1521:1521 \
  -e ORACLE_PWD="$ORACLE_PWD" \
  -v OracleDBData:/opt/oracle/oradata \
  container-registry.oracle.com/database/free:latest-lite
```

Wait until the logs include `DATABASE IS READY TO USE!`, then verify `FREEPDB1`:

```bash
docker exec -it oracle-free-lite sqlplus system/"$ORACLE_PWD"@FREEPDB1
SELECT sys_context('USERENV', 'CON_NAME') AS container_name FROM dual;
```

## Create App User

```sql
CREATE TABLESPACE ocm_ts
DATAFILE '/opt/oracle/oradata/FREE/FREEPDB1/ocm_ts01.dbf'
SIZE 200M
AUTOEXTEND ON NEXT 100M
SEGMENT SPACE MANAGEMENT AUTO;

CREATE USER ocm IDENTIFIED BY "CHOOSE_A_STRONG_PASSWORD";
GRANT CREATE SESSION, CREATE TABLE, CREATE SEQUENCE, CREATE VIEW, CREATE PROCEDURE TO ocm;
ALTER USER ocm DEFAULT TABLESPACE ocm_ts;
ALTER USER ocm QUOTA UNLIMITED ON ocm_ts;
```

## Environment

```bash
export OCM_DB_USER='ocm'
export OCM_DB_PASSWORD='<app-user-password>'
export OCM_DB_DSN='localhost:1521/FREEPDB1'
export OCM_USER_ID="$USER"
export OCM_AGENT_ID='codex'
```

Run:

```bash
oracle-codex-memory health
oracle-codex-memory migrate
```
