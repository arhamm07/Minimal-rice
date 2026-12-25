#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
command -v python3 >/dev/null || { echo "Install python with pacman first." >&2; exit 1; }
exec python3 -B -m scripts.lifecycle uninstall "$@"
