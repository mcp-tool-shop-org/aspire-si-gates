"""The release, pages, scorecard, and CI workflows keep the repo's security invariants: top-level permissions {},
persist-credentials: false on every checkout, every action pinned by 40-char commit SHA, and draft-first immutable releases.
tests/ is not part of the package, so this does not touch gates_identity()."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
ALL_WORKFLOWS = ("ci.yml", "release.yml", "pages.yml", "scorecard.yml")


def test_every_workflow_sets_empty_top_level_permissions_and_disables_checkout_credentials():
    for name in ALL_WORKFLOWS:
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        top = text.split("\njobs:", 1)[0]
        assert re.search(r"(?m)^permissions:\s*\{\s*\}\s*$", top), f"{name}: missing top-level permissions: {{}}"
        checkouts = list(re.finditer(r"uses:\s*actions/checkout@\S+[^\n]*(?:\n\s+with:\s*\n(?:\s+[^\n]+\n)+)?", text))
        assert checkouts or name == "pages.yml"
        for m in checkouts:
            assert "persist-credentials: false" in m.group(0), f"{name}: checkout missing persist-credentials: false"


def test_release_workflow_uses_draft_first_immutable_release_on_tag():
    text = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    assert "tags: [\"v*\"]" in text or "tags: ['v*']" in text
    assert "--draft" in text and "--verify-tag" in text and "--draft=false" in text
    assert "actions/attest-build-provenance@" in text
    assert "GH_REPO:" in text and "rm -f dist/SHA256SUMS.txt" in text


def test_every_action_is_pinned_by_commit_sha_with_a_version_comment():
    for name in ALL_WORKFLOWS:
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        uses = re.findall(r"uses: (\S+)(.*)", text)
        assert uses, name
        for ref, rest in uses:
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", ref), f"{name}: {ref} is not pinned by commit sha"
            assert re.search(r"# v\d", rest), f"{name}: {ref} has no version comment"


def test_pages_write_and_id_token_are_on_the_deploy_job_only():
    text = (WORKFLOWS / "pages.yml").read_text(encoding="utf-8")
    top = text.split("\njobs:", 1)[0]
    assert "pages: write" not in top and "id-token: write" not in top
    deploy = text.split("\n  deploy:", 1)[1]
    assert "pages: write" in deploy and "id-token: write" in deploy


def test_scorecard_workflow_publishes_results():
    text = (WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8")
    assert "persist-credentials: false" in text
    assert "publish_results: true" in text


def test_release_checks_the_tag_and_gates_version_against_pyproject():
    text = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    assert "GATES_VERSION" in text and "does not match pyproject version" in text
    init = (ROOT / "src" / "aspire_si_gates" / "__init__.py").read_text(encoding="utf-8")
    gates_version = re.search(r'^GATES_VERSION = "([^"]+)"', init, re.MULTILINE).group(1)
    pyproject_version = re.search(
        r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.MULTILINE
    ).group(1)
    assert gates_version == pyproject_version
