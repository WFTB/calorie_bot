#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <backup.dump>"
  exit 1
fi

if [[ ! -f "$1" ]]; then
  echo "Backup file not found: $1"
  exit 1
fi

pg_restore --list "$1" >/dev/null
echo "Backup archive is readable: $1"
