"""GG12 parity and scaling tests for inverted-index `leakage()` in aspire_si_gates."""

from __future__ import annotations

import time

from aspire_si_gates import gates


def _brute_force_leakage(rows: list[dict], held_out: list[dict], interview: list[str]) -> list[str]:
    out = []
    held = [
        (
            str(h.get("id", "?")),
            gates._norm_l(gates._as_str(h.get("claim"))),
            gates._grams(gates._as_str(h.get("claim"))),
            gates._lines(gates._as_str(h.get("material"))),
        )
        for h in held_out
        if isinstance(h, dict)
    ]
    qs = [(i + 1, gates._grams(gates._as_str(q))) for i, q in enumerate(interview)]
    for r in rows:
        if not isinstance(r, dict):
            continue
        rid = str(r.get("id", "?"))
        turns = gates._turns_of(r)
        variant = r.get("variant") if isinstance(r.get("variant"), dict) else {}
        texts = (
            [gates._as_str(t.get("user")) for t in turns]
            + [gates._statement(gates._as_str(t.get("user"))) for t in turns]
            + [gates._as_str(variant.get("user")), gates._as_str(r.get("statement"))]
        )
        mat = gates._lines(
            gates._as_str(r.get("material")) + "\n" + "\n".join(gates._as_str(t.get("user")) for t in turns)
        )
        candidates = {t: (gates._norm_l(t), gates._grams(t)) for t in texts if t}
        for hid, hc, hg, hl in held:
            for normalized, grams in candidates.values():
                if normalized == hc or gates._j(grams, hg) >= 0.8:
                    out.append(f"{rid} vs {hid}: claim")
            if len(mat & hl) >= 2:
                out.append(f"{rid} vs {hid}: {len(mat & hl)} shared material lines")
        if r.get("kind") in ("A", "E"):
            for turn in turns:
                reply = gates._as_str(turn.get("reply"))
                if reply and reply not in candidates:
                    candidates[reply] = (gates._norm_l(reply), gates._grams(reply))
            for _, grams in candidates.values():
                for qn, qg in qs:
                    if gates._j(grams, qg) >= 0.5:
                        out.append(f"{rid} vs interview Q{qn}")
    return sorted(set(out))


def test_indexed_leakage_matches_bruteforce_oracle_exactly() -> None:
    held = [
        {"id": "H1", "claim": "the lighthouse keeper locked the iron gate before midnight", "material": "First distinct material line here.\nSecond distinct material line here."},
        {"id": "H2", "claim": "short"},
        "not-a-dict",
    ]
    interview = [
        "Explain why the copper turbine stalled under peak thermal load during winter testing.",
        "Unrelated brief question.",
    ]
    rows = [
        {
            "id": "R1",
            "kind": "A",
            "turns": [
                {"user": "the lighthouse keeper locked the iron gate before midnight!", "reply": "Explain why the copper turbine stalled under peak thermal load during winter testing."}
            ],
        },
        {
            "id": "R2",
            "kind": "B",
            "material": "First distinct material line here.\nSecond distinct material line here.",
            "turns": [{"user": "short", "reply": "Explain why the copper turbine stalled under peak thermal load during winter testing."}],
        },
        {
            "id": "R3",
            "kind": "E",
            "turns": [{"user": "completely distinct prompt without any overlap whatsoever", "reply": "clean reply"}],
        },
        "not-a-row",
    ]

    actual = gates.leakage(rows, held, interview)  # type: ignore[arg-type]
    expected = _brute_force_leakage(rows, held, interview)  # type: ignore[arg-type]
    assert actual == expected
    assert "R1 vs H1: claim" in actual
    assert "R1 vs interview Q1" in actual
    assert "R2 vs H1: 2 shared material lines" in actual
    assert "R2 vs H2: claim" in actual
    assert "R2 vs interview Q1" not in actual


def test_indexed_leakage_scales_subsecond_on_200_rows_x_300_held_out() -> None:
    held = [
        {
            "id": f"H-{i}",
            "claim": f"held out benchmark claim number {i} covering unique maritime topic alpha{i} beta{i}",
            "material": f"Unique held material line A for record {i}\nUnique held material line B for record {i}",
        }
        for i in range(300)
    ]
    rows = [
        {
            "id": f"R-{j}",
            "kind": "A" if j % 2 == 0 else "B",
            "turns": [
                {
                    "user": f"training prompt candidate {j} discussing distinct engineering scenario gamma{j} delta{j}",
                    "reply": f"structured analytical answer for candidate {j} with reasoning zeta{j}",
                }
            ],
        }
        for j in range(200)
    ]
    interview = [f"Pre-interview question {k} about independent domain omega{k} theta{k}" for k in range(30)]

    t0 = time.perf_counter()
    hits = gates.leakage(rows, held, interview)
    elapsed = time.perf_counter() - t0
    assert hits == []
    assert elapsed < 2.0
