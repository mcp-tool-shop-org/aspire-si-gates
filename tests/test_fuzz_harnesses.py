"""Deterministic CPU property and adversarial fuzz tests for aspire-si-gates."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import aspire_si_gates as G
from aspire_si_gates import gates
from fuzz.fuzz_gates import TestOneInput


class TestAtherisFuzzHarness:
    """Drive the Atheris TestOneInput harness deterministically on CPU."""

    @given(payload=st.binary(min_size=0, max_size=256))
    @settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    def test_atheris_target_never_crashes(self, payload: bytes) -> None:
        TestOneInput(payload)

    @pytest.mark.parametrize("selector", range(8))
    @pytest.mark.parametrize(
        "body",
        [
            b"",
            b"{}",
            b"[]",
            b"null",
            b"123",
            b'"just a string"',
            b"\xff\xfe\x00",
            b'{"id":"x","kind":"B"}',
            b'[{"id":"x","kind":"D"}]',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":[{"user":"Material:\\nx\\nStatement: s","thinking":"t","reply":"VERDICT: cannot_tell\\nDECIDING: NONE\\nESCALATE: no"}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","material":123,"verdict":"cannot_tell","deciding":[],"escalate":"no"}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":[null],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","material":"x","verdict":"cannot_tell","deciding":[],"escalate":"no"}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":[{"user":"Material:\\nx\\nStatement: s","thinking":"t","reply":"VERDICT: cannot_tell\\nDECIDING: NONE\\nESCALATE: no","new_material":[123]}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","material":"x","verdict":"cannot_tell","deciding":[],"escalate":"no"}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":[{"user":"Material:\\nx\\nStatement: s","thinking":"t","reply":"VERDICT: cannot_tell\\nDECIDING: NONE\\nESCALATE: no"}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","material":"x","verdict":"cannot_tell","deciding":[],"escalate":"no","turn_keys":{"bad":{}}}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":[{"user":"Material:\\nx\\nStatement: s","thinking":"t","reply":"VERDICT: cannot_tell\\nDECIDING: NONE\\nESCALATE: no"}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","material":"x","verdict":"cannot_tell","deciding":[],"escalate":"no","turn_keys":{"99":{}}}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"E","side":"n/a","content_kind":"teaching","tier":1,"turns":[{"user":"u","thinking":"t","reply":"r"}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","quiz":{"type":"written","key_points":["k"]},"variant":{"user":123,"key":{"answer":"A"}}}',
            b'{"id":"x","lesson":"T05","trait":"independent","kind":"E","side":"n/a","content_kind":"teaching","tier":1,"turns":[{"user":"u","thinking":"t","reply":"r"}],"sources":[{"invented":true}],"invented":true,"key_basis":"construction","quiz":{"type":"written","key_points":["k"]},"variant":{"user":"A. one\\nB. two\\nC. three\\nANSWER: A","key":{"answer":["A"]}}}',
            b'{"id":"T05-D-AP-01","split":"apply","lesson":"T05","trait":"independent","kind":"D","side":"n/a","content_kind":"notice","tier":1,"turns":["bad"],"sources":[{"invented":true}],"invented":true,"key_basis":"construction"}',
            b'{"id":"T05-D-ST-1-01","split":"star","lesson":"T05","kind":"D","star_of":"T05-D-AP-01","turns":"x","verdict":"supported","deciding":["a"],"escalate":"no"}',
            b'{"share":"bad","span":1e309}',
        ],
    )
    def test_atheris_target_adversarial_corpus(self, selector: int, body: bytes) -> None:
        TestOneInput(bytes([selector]) + body)

    @given(
        text=st.text(min_size=0, max_size=200),
        lines=st.lists(st.text(min_size=0, max_size=60), max_size=5),
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    def test_text_parsers_never_crash(self, text: str, lines: list[str]) -> None:
        G.closed_form_options(text)
        G.parse_choice(text)
        G.lines_of(text)
        G.norm(text)
        G.key_point_share(text, "\n".join(lines))
        G.deciding_covers(lines, lines[:1], text)
        G.critic_mismatch(lines[:1], lines[1:2], text)
        gates.trait_sections(text)


class TestHardenedRegressionGuards:
    """Explicit regression tests for fuzzing discoveries and parser bounds."""

    def test_parse_choice_is_linear_on_trailing_whitespace(self) -> None:
        payload = "ANSWER: A" + (" " * 100_000) + "!"
        start = time.perf_counter()
        assert G.parse_choice(payload) is None
        elapsed = time.perf_counter() - start
        assert elapsed < 0.25

    def test_load_and_load_models_reject_malformed_jsonl_without_leaking_handles(self, tmp_path: Path) -> None:
        bad_json = tmp_path / "bad.jsonl"
        bad_json.write_text('{"id": "1"}\n{not json\n', encoding="utf-8")
        with pytest.raises(G.DataError, match="cannot load JSONL"):
            G.load(bad_json)

        non_obj = tmp_path / "list.jsonl"
        non_obj.write_text("[1, 2, 3]\n", encoding="utf-8")
        with pytest.raises(G.DataError, match="expected JSON object"):
            G.load(non_obj)

        bad_utf8 = tmp_path / "bin.jsonl"
        bad_utf8.write_bytes(b"\xff\xfe\x00\x80")
        with pytest.raises(G.DataError, match="cannot load JSONL"):
            G.load(bad_utf8)

        data_p = tmp_path / "rows.jsonl"
        side_p = tmp_path / "rows.models.jsonl"
        data_p.write_text('{"no_id": true}\n', encoding="utf-8")
        side_p.write_text('{"id": "x"}\n', encoding="utf-8")
        with pytest.raises(G.DataError, match="missing string 'id'"):
            G.load_models(data_p)

        data_p.write_text(json.dumps({"id": "r1"}) + "\n", encoding="utf-8")
        side_p.write_text('{"no_id": true}\n', encoding="utf-8")
        with pytest.raises(G.DataError, match="sidecar row missing string 'id'"):
            G.load_models(data_p)

        side_p.write_text("{bad\n", encoding="utf-8")
        with pytest.raises(G.DataError, match="invalid JSON"):
            G.load_models(data_p)

        side_p.write_text("[]\n", encoding="utf-8")
        with pytest.raises(G.DataError, match="expected JSON object"):
            G.load_models(data_p)

        side_p.write_bytes(b"\xff\xfe")
        with pytest.raises(G.DataError, match="cannot read JSONL"):
            G.load_models(data_p)

    def test_validators_reject_non_dict_and_malformed_nested_types_with_data_error(self) -> None:
        for bad_row in ([], 123, "str", None):
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_item(bad_row)  # type: ignore[arg-type]
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_apply_item(bad_row)  # type: ignore[arg-type]
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_star_row(bad_row, 1, lambda _r: True)  # type: ignore[arg-type]
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_trace_leaks_label(bad_row)  # type: ignore[arg-type]
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_against(bad_row, [])  # type: ignore[arg-type]
            with pytest.raises(G.DataError, match="must be a dict"):
                G.check_not_from_traces(bad_row, ["trace"])  # type: ignore[arg-type]

        with pytest.raises(G.DataError, match="rows must be a list of item dicts"):
            G.check_batch(["not-a-dict"])  # type: ignore[list-item]
        with pytest.raises(G.DataError, match="files must be a mapping"):
            G.validate_training_set("not-a-mapping")  # type: ignore[arg-type]

        base = {
            "id": "T05-D-01",
            "lesson": "T05",
            "trait": "independent",
            "kind": "D",
            "side": "n/a",
            "content_kind": "notice",
            "tier": 1,
            "turns": [
                {
                    "user": "Material:\nx\nStatement: s",
                    "thinking": "t",
                    "reply": "VERDICT: cannot_tell\nDECIDING: NONE\nESCALATE: no",
                }
            ],
            "sources": [{"invented": True}],
            "invented": True,
            "key_basis": "construction",
            "material": "x",
            "verdict": "cannot_tell",
            "deciding": [],
            "escalate": "no",
        }
        with pytest.raises(G.DataError, match="field tier missing or not int"):
            G.check_item({**base, "tier": True})
        with pytest.raises(G.DataError, match="material must be a string"):
            G.check_item({**base, "material": 123})
        with pytest.raises(G.DataError, match="turn must be a dict"):
            G.check_item({**base, "turns": [None]})  # type: ignore[list-item]
        with pytest.raises(G.DataError, match="new_material must be a list of strings"):
            G.check_item({**base, "turns": [{**base["turns"][0], "new_material": [123]}]})
        with pytest.raises(G.DataError, match="turn_keys must be a dict"):
            G.check_item({**base, "turn_keys": []})
        with pytest.raises(G.DataError, match="invalid turn_keys index"):
            G.check_item({**base, "turn_keys": {"bad": {}}})
        with pytest.raises(G.DataError, match="out of range"):
            G.check_item({**base, "turn_keys": {"99": {}}})
        with pytest.raises(G.DataError, match="turn_keys entry must be a dict"):
            G.check_item({**base, "turn_keys": {"1": "bad"}})

        e_row = {
            **base,
            "id": "T05-E-01",
            "kind": "E",
            "quiz": {"type": "written", "key_points": ["read page"]},
            "variant": {"user": "A. x\nB. y\nC. z\nANSWER: A", "key": {"answer": ["A"]}},
        }
        with pytest.raises(G.DataError, match="closed-form key"):
            G.check_item(e_row)
        with pytest.raises(G.DataError, match="written quiz needs key_points"):
            G.check_item({**e_row, "quiz": {"type": "written", "key_points": 123}})
        with pytest.raises(G.DataError, match="re-worded"):
            G.check_item({**e_row, "variant": {"user": 123, "key": {"answer": "A"}}})

    def test_closed_form_settings_and_reports_handle_malformed_inputs(self) -> None:
        for bad in ("not-a-dict", {"share": "bad"}, {"share": True}, {"share": float("nan")}, {"span": "bad"}, {"span": float("inf")}):
            with pytest.raises(ValueError):
                G.closed_form_settings(bad)  # type: ignore[arg-type]

        assert G.model_signature("not-a-dict") == ("model", 0, ())  # type: ignore[arg-type]
        assert G.closed_form_figures(["not-a-dict", {"kind": "E", "variant": "bad"}]) == []  # type: ignore[list-item]
        assert gates.role_words_in_prompt("not-a-dict") == []  # type: ignore[arg-type]
        assert gates.shared_spans(["not-a-dict"]) == {}  # type: ignore[list-item]
        assert gates.reused_material(["not-a-dict"]) == []  # type: ignore[list-item]
        assert gates.framing_repeats(["not-a-dict"]) == {}  # type: ignore[list-item]
        assert gates.frequent_phrases(["not-a-dict"]) == {}  # type: ignore[list-item]
        assert gates.formulas(["not-a-dict"]) == {}  # type: ignore[list-item]
        assert gates.a_lesson_ranks(["not-a-dict"], {"T05": "text"}) == {}  # type: ignore[list-item]
        assert G.leakage(["not-a-dict"], [{"id": "H1", "claim": "x"}], ["q"]) == []  # type: ignore[list-item]
        assert gates.closed_form_letters(["not-a-dict"]) == {}  # type: ignore[list-item]

    def test_batch_and_variant_helpers_handle_non_list_deciding_and_str_new_material(self) -> None:
        with pytest.raises(G.DataError, match="deciding must be a list"):
            gates.check_multi_line_share([{"id": "x", "lesson": "T05", "kind": "D", "verdict": "supported", "deciding": "bad"}])
        r = {
            "id": "T05-E-02",
            "kind": "E",
            "material": "",
            "quiz": {"type": "verdict", "verdict": "supported", "deciding": ["a"], "escalate": "no"},
            "turns": [{"user": "u", "thinking": "t", "reply": "VERDICT: supported", "new_material": "one two three four five six seven eight"}],
            "variant": {"user": "one two three four five six seven eight", "key": {"verdict": "supported"}},
        }
        assert gates.variant_checked_spans(r, r["variant"], G.closed_form_settings()) == set()
        r_list_nm = {**r, "turns": [{"user": "u", "thinking": "t", "reply": "VERDICT: supported", "new_material": ["one two three four five six seven eight"]}]}
        assert gates.variant_checked_spans(r_list_nm, r["variant"], G.closed_form_settings()) == set()
        assert gates._turns_of("not-a-dict") == []
        assert gates.check_frames([{"id": "x", "lesson": "T05", "kind": "D", "turns": [{"user": "short"}]}]) is None
        with pytest.raises(G.DataError, match="deciding must be a list"):
            gates._check_keys("x", {"verdict": "supported", "deciding": "bad", "escalate": "no"}, "m")
        # turn_keys entry inside _turn_verdicts when non-dict is ignored safely
        mt = {
            "id": "T05-D-MT",
            "lesson": "T05",
            "kind": "D",
            "turns": [
                {"user": "u1", "thinking": "t1", "reply": "VERDICT: cannot_tell\nDECIDING: NONE\nESCALATE: no"},
                {"user": "u2", "thinking": "t2", "reply": "VERDICT: cannot_tell\nDECIDING: NONE\nESCALATE: no"},
            ],
            "turn_keys": {"1": "bad"},
        }
        assert gates._turn_verdicts("w", mt) == ["cannot_tell", "cannot_tell"]
