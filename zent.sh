#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ "$EUID" -ne 0 ]; then
    echo "[ZentEditor] Root privileges required. Requesting sudo..."
    exec sudo "$0" "$@"
fi

if [ ! -f "./libzentcore.so" ]; then
    echo "[ZentEditor] Compiling libzentcore.so..."
    make
fi

exec python3 "$SCRIPT_DIR/zent_editor.py" "$@"
