#!/bin/sh
# Launch from the project root, even when called from another directory.
set -eu

CDPATH= cd "$(dirname "$0")" || exit 1

if ! command -v uv >/dev/null 2>&1; then
    printf '%s\n' 'uv is required. Install it from https://docs.astral.sh/uv/getting-started/installation/' >&2
    exit 1
fi

exec uv run --locked python -B -X utf8 pompeii/serve.py "$@"
