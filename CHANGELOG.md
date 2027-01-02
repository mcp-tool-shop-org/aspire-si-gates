# Changelog

All notable changes to this project are recorded here, in the Keep a Changelog format.

## [1.8.5] - 2027-01-02

- Eliminated quadratic ReDoS behavior in the answer parser, indexed leakage-guard 5-grams and material lines for subsecond checks, pruned infrequent n-grams in `frequent_phrases`, and skipped unrelated-lesson indexing in stateless `check_against` ([#20](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/20), [#21](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/21), [#22](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/22)).
- Added PR docs site builds, `site/` npm caching, and PR-only CI cancellation ([#20](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/20), [#23](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/23)).
- Bumped `GATES_VERSION` and package metadata to `1.8.5`.

## [1.8.4] - 2026-12-29

- Hardened quiz/checker input validation, indexed accepted rows for faster batch checks, improved Starlight handbook accessibility, and raised `DataError` (instead of uncaught `TypeError`) on unhashable JSON fields ([#17](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/17), [#18](https://github.com/mcp-tool-shop-org/aspire-si-gates/pull/18)).
- Bumped `GATES_VERSION` and package metadata to `1.8.4`.

## [1.8.3] - 2026-12-09

- Set `GH_REPO: ${{ github.repository }}` on the `release` job's `gh release` steps in `.github/workflows/release.yml` so draft creation, asset upload, and publishing succeed without a `.git` checkout.
- Bumped `GATES_VERSION` and package metadata to `1.8.3`.

## [1.8.2] - 2026-12-09

- Excluded `dist/SHA256SUMS.txt` before `pypa/gh-action-pypi-publish` in `.github/workflows/release.yml` so PyPI upload receives only the wheel and sdist while GitHub Release provenance and asset upload keep `SHA256SUMS.txt`.
- Bumped `GATES_VERSION` and package metadata to `1.8.2`.

## [1.8.1] - 2026-12-08

- Hardened CI, release, Pages, and OpenSSF Scorecard workflows with empty top-level `permissions: {}`, `persist-credentials: false` on checkouts, 40-character commit-SHA action pins, Dependabot configuration, SLSA build provenance attestation, and draft-first immutable GitHub Releases.
- Added Atheris fuzzing harness (`fuzz/fuzz_gates.py`), workflow and fuzz harness regression tests (`tests/test_workflows.py`, `tests/test_fuzz_harnesses.py`), and ReDoS/validation hardening in `gates.py` and `context.py`.
- Added `uv.lock` for frozen dependency installs and OSV `pip-audit` checks, plus `CONTRIBUTING.md`, expanded `SECURITY.md`, updated `atlas/` maps, and added the OpenSSF Best Practices passing badge.
- Bumped `GATES_VERSION` and package metadata to `1.8.1`.

## [1.8.0] - 2026-12-06

- Migrated the standalone gate tests to a strictly synthetic toy corpus (generic `SYN-*` / `SYN-AP-*` ids and
  invented prose such as `Alpha Corp`), with no sealed evaluation data or Verifier curriculum text. The new tests
  cover the training/apply boundary refusals, the planted-flaw trace-leak gate and its two-step carve-out, the
  incremental `check_against` exclusivity rules, and every whole-set gate (floors, pairs, diversity, formula and
  phrase caps, the freeze report and `validate_training_set`).
- This lifts coverage of the repository's own tests from 68% to 100%, so the CI coverage floor is ratcheted from
  68 to 90 (`--cov-fail-under=90`).
- No change to the shipped package source behaviour beyond the version string, so `gates_identity()` reports a new
  hash only because its version field changed.

## 1.7.6 - first PyPI release (2026-10-29)

- Published to PyPI as `aspire-si-gates` 1.7.6 (trusted publishing, with provenance). Role-set and
  reasoning-dataset-lab depend on it by name instead of by git URL, which PyPI does not allow.
- The package source is unchanged, so `gates_identity()` reports the same hash as before.
- Added: PyPI metadata, `scripts/verify.sh`, a release workflow, a landing page and handbook, translations of the
  README, and a security policy with supported versions and a response timeline.

## 1.7.6 - moved out of aspire-si (2026-10-24)

- Moved out of aspire-si into its own repository. The package source is byte-identical to aspire-si at `6a603baa`
  (`packages/aspire-si-gates`), so `gates_identity()` reports the same hash as before the move.
- Coverage of this repository's own tests: 68%, floor 68 (target 90). Further gate cases are exercised by aspire-si's
  Stage 1 tests.
