#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: scripts/local-oracle-free.sh start|stop|status|logs"
}

runtime() {
  if command -v podman >/dev/null 2>&1; then
    echo "podman"
    return
  fi
  if command -v docker >/dev/null 2>&1; then
    echo "docker"
    return
  fi
  echo "Neither podman nor docker is available." >&2
  exit 1
}

container_name="${OCM_ORACLE_CONTAINER_NAME:-oracle-free-lite}"
volume_name="${OCM_ORACLE_VOLUME_NAME:-OracleDBData}"
image_name="${OCM_ORACLE_IMAGE:-container-registry.oracle.com/database/free:latest-lite}"
oracle_pwd="${ORACLE_PWD:-CHANGE_ME_ORACLE_SYS_PASSWORD}"
cmd="${1:-}"

if [[ -z "$cmd" ]]; then
  usage
  exit 2
fi

engine="$(runtime)"

case "$cmd" in
  start)
    "$engine" volume inspect "$volume_name" >/dev/null 2>&1 || "$engine" volume create "$volume_name" >/dev/null
    if "$engine" container inspect "$container_name" >/dev/null 2>&1; then
      "$engine" start "$container_name" >/dev/null
    else
      "$engine" run -d \
        --name "$container_name" \
        -p 1521:1521 \
        -e ORACLE_PWD="$oracle_pwd" \
        -v "$volume_name:/opt/oracle/oradata" \
        "$image_name" >/dev/null
    fi
    echo "Started $container_name with $engine. DSN: localhost:1521/FREEPDB1"
    ;;
  stop)
    "$engine" stop "$container_name"
    ;;
  status)
    "$engine" ps --filter "name=$container_name"
    ;;
  logs)
    "$engine" logs -f "$container_name"
    ;;
  *)
    usage
    exit 2
    ;;
esac
