# Changelog

All notable changes to this project are recorded here, in the Keep a Changelog format.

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
