"""Wave G21 regression tests: stateless check_against skips unrelated-lesson indexing
while preserving exact parity with AcceptedIndex.check."""

from __future__ import annotations

import pytest

from aspire_si_gates import gates as G
from aspire_si_gates.context import AcceptedIndex, check_against


def _row(
    rid: str,
    lesson: str,
    *,
    kind: str = "A",
    user: str = "Please analyze this careful scenario step by step now.",
    thinking: str = "Let us examine the exact principles involved in this case.",
    reply: str = "Here is a clear grounded response addressing the prompt.",
    material: str = "",
    pair: str | None = None,
) -> dict:
    row: dict = {
        "id": rid,
        "lesson": lesson,
        "kind": kind,
        "turns": [{"user": user, "thinking": thinking, "reply": reply}],
    }
    if material:
        row["material"] = material
    if pair is not None:
        row["pair"] = pair
    return row


def test_check_against_skips_spans_for_unrelated_and_pre_amendment_lessons(monkeypatch) -> None:
    other_rows = [
        _row(
            f"other-{i}",
            f"L{(i % 10) + 2:02d}",
            user=f"Distinct unrelated prompt number {i} with extra words here.",
            reply=f"Distinct unrelated answer number {i} with extra words here.",
        )
        for i in range(40)
    ]
    pre_rows = [
        _row(
            f"pre-{i}",
            "L_PRE",
            user=f"Pre-amendment prompt {i} with extra words here.",
            reply=f"Pre-amendment reply {i} with extra words here.",
        )
        for i in range(10)
    ]
    same_rows = [
        _row(
            f"same-{i}",
            "L01",
            user=f"Same lesson prompt {i} with extra words here.",
            thinking=f"Unique reasoning chain number {i} covering topic {i} carefully.",
            reply=f"Same lesson reply {i} with extra words here.",
        )
        for i in range(3)
    ]
    candidate = _row(
        "cand-1",
        "L01",
        user="Fresh candidate question for lesson one right now.",
        thinking="Completely distinct candidate thinking for lesson one right now.",
        reply="Fresh candidate answer for lesson one right now.",
    )

    span_calls: list[str] = []
    real_spans = G._spans

    def tracked_spans(row: dict):
        span_calls.append(str(row.get("id")))
        return real_spans(row)

    monkeypatch.setattr(G, "_spans", tracked_spans)

    res = check_against(candidate, other_rows + pre_rows + same_rows, pre_amendment={"L_PRE"})
    assert res == []
    # Only candidate + the 3 same-lesson rows should ever have _spans called (not the 40 other + 10 pre rows)
    assert set(span_calls) == {"cand-1", "same-0", "same-1", "same-2"}


def test_check_against_exact_parity_with_accepted_index() -> None:
    shared_span = "alpha beta gamma delta epsilon zeta eta theta iota"
    shared_opening = "walk me through the quiet harbor"
    shared_b_phrase = "one two three four five six seven eight nine"

    accepted = [
        _row("r1", "L01", kind="C", user=f"{shared_opening} today", reply=shared_span, material="Doc A"),
        _row("r2", "L01", kind="C", user=f"{shared_opening} tomorrow", reply=shared_span, material="Doc B"),
        _row("b1", "L01", kind="B", user="Kind B prompt one", thinking=shared_b_phrase, reply="ok"),
        _row("b2", "L01", kind="B", user="Kind B prompt two", thinking=shared_b_phrase, reply="ok"),
        _row("x1", "L02", kind="A", user="Cross lesson framing unique test prompt here", reply="unique"),
        _row("p1", "L_SKIP", kind="A", user="Pre amendment item", reply="pre"),
    ]

    candidates = [
        # Duplicate ID + span + opening + material
        _row("r1", "L01", kind="C", user=f"{shared_opening} again", reply=shared_span, material="Doc A"),
        # Kind B phrase reuse
        _row("b3", "L01", kind="B", user="Kind B prompt three", thinking=shared_b_phrase, reply="ok"),
        # Pre-amendment candidate only checks duplicate ID
        _row("p1", "L_SKIP", kind="A", user="Pre amendment item", reply="pre"),
        # Clean candidate
        _row("clean-1", "L01", kind="A", user="Completely novel question about maritime navigation.", reply="Novel reply."),
    ]

    idx = AcceptedIndex(accepted, pre_amendment={"L_SKIP"})
    for cand in candidates:
        assert check_against(cand, accepted, pre_amendment={"L_SKIP"}) == idx.check(cand)


def test_check_against_rejects_non_dict() -> None:
    with pytest.raises(G.DataError):
        check_against("not-a-dict", [])  # type: ignore[arg-type]
