"""Regression tests for Wave G15: linear-time parse_answer and pruned frequent_phrases."""

from __future__ import annotations

import re
import time

from aspire_si_gates.answer_format import parse_answer
from aspire_si_gates.gates import (
    FUNCTION_WORDS,
    MAX_PHRASE_SHARE,
    TASK_WORDS,
    _as_str,
    _target_lines,
    _turns_of,
    frequent_phrases,
)


def _reference_frequent_phrases(rows: list[dict], max_share: float = MAX_PHRASE_SHARE) -> dict:
    """Original unpruned brute-force reference for exact-equivalence verification."""
    per: dict = {}
    turns: dict = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        lesson = _as_str(r.get("lesson")) or "?"
        grams_by_turn: dict = {}
        for i, line in _target_lines(r):
            w = re.findall(r"[a-z0-9']+|\[q\]", line)
            g = grams_by_turn.setdefault(i, set())
            last_content = -1
            for end, word in enumerate(w):
                if word not in FUNCTION_WORDS and word not in TASK_WORDS and word != "[q]":
                    last_content = end
                for start in range(max(0, end - 6), min(end, last_content + 1)):
                    g.add(" ".join(w[start : end + 1]))
        turns[lesson] = turns.get(lesson, 0) + len(_turns_of(r))
        for g in grams_by_turn.values():
            for ph in g:
                per[(lesson, ph)] = per.get((lesson, ph), 0) + 1
    hits = {k: (v, turns[k[0]]) for k, v in per.items() if v > max_share * turns[k[0]]}
    shorter = set()
    for (lesson, phrase), counts in hits.items():
        words = phrase.split()
        for n in range(2, len(words)):
            for i in range(len(words) - n + 1):
                key = (lesson, " ".join(words[i : i + n]))
                if hits.get(key) == counts:
                    shorter.add(key)
    return {k: v for k, v in hits.items() if k not in shorter}


def test_parse_answer_linear_on_adversarial_blank_lines():
    """Crafted inputs with tens of thousands of blank lines must not backtrack quadratically."""
    adversarial = "\n" * 40_000 + "   "
    t0 = time.perf_counter()
    res = parse_answer(adversarial)
    elapsed = time.perf_counter() - t0
    assert res == {"verdict": None, "verdict_raw": None, "deciding": None, "escalate": None}
    assert elapsed < 0.25, f"parse_answer took {elapsed:.3f}s on 40k blank lines"

    valid = "\n" * 10_000 + "  VERDICT : supported \nDECIDING: line one\n\tESCALATE: no\n"
    t1 = time.perf_counter()
    parsed = parse_answer(valid)
    assert time.perf_counter() - t1 < 0.25
    assert parsed == {
        "verdict": "supported",
        "verdict_raw": "supported",
        "deciding": "line one",
        "escalate": "no",
    }


def test_parse_answer_does_not_cross_newlines_for_tag_colon():
    """A tag name followed by a newline and a stray colon on the next line must not match."""
    text = "VERDICT\n: supported\nDECIDING: ok\nESCALATE: no\n"
    parsed = parse_answer(text)
    assert parsed["verdict"] is None
    assert parsed["deciding"] == "ok"


def test_frequent_phrases_exact_equivalence_and_pruning():
    """Apriori bigram-pruned frequent_phrases matches brute-force output identically."""
    rows: list[dict] = []
    # Lesson A: 10 rows with a repeated 5-gram (60% > 25%), a repeated 2-gram (40%), and unique tails
    for idx in range(10):
        shared = "clear audit trail proves provenance" if idx < 6 else f"unique alpha{idx} beta{idx}"
        pair = "strict boundary" if idx < 4 else f"distinct gamma{idx}"
        rows.append(
            {
                "id": f"LA-{idx}",
                "lesson": "L99",
                "turns": [
                    {
                        "user": "Review this note.",
                        "thinking": f"Inspecting {shared} alongside {pair} and item{idx} delta{idx}.",
                        "reply": f"VERDICT: supported\nDECIDING: {shared}\nESCALATE: no\nNote on {shared}.",
                    }
                ],
            }
        )
    # Lesson B: all unique words -> hot_bg is empty, hits should be empty
    for idx in range(6):
        rows.append(
            {
                "id": f"LB-{idx}",
                "lesson": "L98",
                "turns": [
                    {
                        "user": "Check.",
                        "thinking": f"omega{idx} sigma{idx} tau{idx}",
                        "reply": f"VERDICT: unsupported\nDECIDING: x\nESCALATE: no\nkappa{idx} lambda{idx}",
                    }
                ],
            }
        )
    # Lesson C: turn with single-word line (tests empty by_turn skip branch)
    rows.append(
        {
            "id": "LC-0",
            "lesson": "L97",
            "turns": [{"user": "Check.", "thinking": "solo", "reply": "VERDICT: cannot_tell\nDECIDING: none\nESCALATE: no"}],
        }
    )

    got = frequent_phrases(rows, skip=set(), max_share=MAX_PHRASE_SHARE)
    expected = _reference_frequent_phrases(rows, max_share=MAX_PHRASE_SHARE)
    assert got == expected
    assert ("L99", "note on clear audit trail proves provenance") in got
    assert ("L99", "inspecting clear audit trail proves provenance alongside") in got
    assert all(lesson != "L98" for lesson, _ in got)
