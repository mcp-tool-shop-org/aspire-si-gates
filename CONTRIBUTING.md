# Contributing to aspire-si-gates

Thank you for your interest in contributing to `aspire-si-gates`.

## Prerequisites

- Python 3.10 or newer (locked development environment targets Python 3.11+)
- [`uv`](https://docs.astral.sh/uv/) for locked dev dependency management
- Node.js 22+ (only if modifying `site/` or updating `atlas/`)

## Development Setup

```bash
git clone https://github.com/mcp-tool-shop-org/aspire-si-gates.git
cd aspire-si-gates
uv sync --frozen --all-groups
```

## Verification

Run lint, tests (with warnings treated as errors), coverage, and wheel smoke build before opening a pull request:

```bash
uv run --no-sync ruff check .
uv run --no-sync pytest -W error -q --cov=src/aspire_si_gates --cov-report=term --cov-fail-under=90
bash scripts/verify.sh
```

If you change tracked files or module exports, refresh the committed boundary map and verify it:

```bash
npx --yes @dogfood-lab/atlas@1.28.0 map
npx --yes @dogfood-lab/atlas@1.28.0 check
```

## Contract Notes

- Keep the runtime package **standard-library only** (`dependencies = []` in `pyproject.toml`).
- `src/aspire_si_gates/answer_format.py` and `src/aspire_si_gates/scorer_rules.py` are mirrored by hash-frozen evaluation harnesses; do not alter them independently.
- All test fixtures must use strictly synthetic toy data with zero real evaluation items.
- Keep `GATES_VERSION` in `src/aspire_si_gates/__init__.py` aligned with `version` in `pyproject.toml`.

## Pull Requests

1. Create a focused branch from `main`.
2. Add or update unit and property/fuzz tests in `tests/` for any bug fix or gate change.
3. Ensure CI, Ruff, `pytest -W error`, `pip-audit`, and `atlas check` pass before requesting review.

## Security

Please report security issues privately via [GitHub Security Advisories](https://github.com/mcp-tool-shop-org/aspire-si-gates/security/advisories/new) — see [SECURITY.md](SECURITY.md).
