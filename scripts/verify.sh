#!/usr/bin/env bash
# One command: lint, tests, build, and a smoke import of the built wheel.
set -euo pipefail
cd "$(dirname "$0")/.."
uv run --no-sync ruff check .
uv run --no-sync pytest -W error -q
rm -rf dist
uv build --out-dir dist
uv run --no-sync twine check --strict dist/*
uv run --isolated --no-project --with dist/*.whl python -c "import aspire_si_gates as g; print(g.gates_identity())"
echo "verify: OK"
