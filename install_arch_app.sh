#!/usr/bin/env bash
# ==============================================================================
#  Luna-Ai installer — Arch Linux Wrapper
#  Delegates directly to the unified Luna-Ai installer (install.sh)
# ==============================================================================

set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -f "$SCRIPT_DIR/install.sh" ]]; then
    echo "Error: Could not find install.sh in $SCRIPT_DIR" >&2
    exit 1
fi

exec bash "$SCRIPT_DIR/install.sh" --distro arch "$@"
