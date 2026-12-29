"""WS06 [2b133733] — unhashable JSON fields (list/dict) must raise DataError, never TypeError."""

from __future__ import annotations

import pytest

from aspire_si_gates.context import AcceptedIndex, check_against, check_not_from_traces
from aspire_si_gates.gates import (
    DataError,
    _check_keys,
    a_lesson_ranks,
    batch_report,
    check_apply_item,
    check_batch,
    check_floors,
    check_formulas,
    check_framing_fits,
    check_item,
    check_material_reuse,
    check_multi_line_share,
    check_pairs,
    check_phrases,
    check_puzzles,
    check_spans,
    check_trace_leaks,
    freeze_report,
    reused_material,
    shared_spans,
    validate,
    validate_training_set,
)


BAD_UNHASHABLE = [["L1"], {"k": "v"}]


def _base_item(**overrides):
    row = {
        "id": "T01-C-99",
        "lesson": "T01",
        "trait": "accuracy",
        "kind": "C",
        "side": "a",
        "content_kind": "record",
        "tier": 1,
        "material": "Alpha line one.",
        "turns": [
            {
                "user": "Material:\nAlpha line one.\nStatement: Alpha holds.\nChecker verdict: supported",
                "thinking": "Checked.",
                "reply": "VERDICT: supported\nDECIDING: Alpha line one.\nESCALATE: no",
            }
        ],
        "sources": [{"invented": True}],
        "invented": True,
        "key_basis": "construction",
        "verdict": "supported",
        "deciding": ["Alpha line one."],
        "escalate": "no",
        "planted_flaw": "none",
    }
    row.update(overrides)
    return row


@pytest.mark.parametrize("bad", BAD_UNHASHABLE)
def test_item_validators_reject_unhashable_fields_with_data_error(bad):
    with pytest.raises(DataError):
        check_item(_base_item(id=bad))
    with pytest.raises(DataError):
        check_item(_base_item(lesson=bad))
    with pytest.raises(DataError):
        check_item(_base_item(kind=bad))
    with pytest.raises(DataError):
        check_item(_base_item(verdict=bad))
    with pytest.raises(DataError):
        check_item(_base_item(planted_flaw=bad))
    with pytest.raises(DataError):
        _check_keys("test", {"verdict": bad, "deciding": [], "escalate": "no"}, "")
    with pytest.raises(DataError):
        check_apply_item(
            _base_item(
                id="T10-C-AP-99",
                split="apply",
                lesson="T10",
                r10_twin={"statement": "Other claim.", "verdict": bad},
            )
        )


@pytest.mark.parametrize("bad", BAD_UNHASHABLE)
def test_batch_validators_reject_unhashable_fields_with_data_error(bad):
    bad_lesson = _base_item(lesson=bad)
    bad_id = _base_item(lesson="T02", id=bad)
    bad_pair = _base_item(lesson="T02", pair=bad)

    for fn in (
        check_multi_line_share,
        check_floors,
        check_pairs,
        check_spans,
        check_framing_fits,
        check_material_reuse,
        check_puzzles,
        check_phrases,
        check_formulas,
        check_trace_leaks,
        check_batch,
        batch_report,
        shared_spans,
        reused_material,
    ):
        with pytest.raises(DataError):
            fn([bad_lesson])

    with pytest.raises(DataError):
        check_trace_leaks([bad_id])
    with pytest.raises(DataError):
        check_material_reuse([bad_pair, _base_item(lesson="T02", id="T02-C-98", pair=bad)])
    with pytest.raises(DataError):
        a_lesson_ranks([_base_item(kind="A", lesson=bad)], {"T01": "trait text"})
    with pytest.raises(DataError):
        freeze_report([_base_item(lesson=bad, verdict="cannot_tell", deciding=[])])


@pytest.mark.parametrize("bad", BAD_UNHASHABLE)
def test_training_set_validators_reject_unhashable_fields_with_data_error(bad):
    with pytest.raises(DataError):
        validate([_base_item(lesson=bad)])
    with pytest.raises(DataError):
        validate_training_set({"batch1-t01.jsonl": [_base_item(lesson=bad)]})
    with pytest.raises(DataError):
        validate_training_set({"batch1-t01.jsonl": [_base_item(split="star", id=bad)]})


@pytest.mark.parametrize("bad", BAD_UNHASHABLE)
def test_context_validators_reject_unhashable_fields_with_data_error(bad):
    with pytest.raises(DataError):
        check_against(_base_item(id=bad), [])
    with pytest.raises(DataError):
        check_against(_base_item(lesson=bad), [])
    with pytest.raises(DataError):
        check_against(_base_item(pair=bad), [])
    with pytest.raises(DataError):
        check_against(_base_item(), [_base_item(id=bad)])
    with pytest.raises(DataError):
        check_against(_base_item(), [_base_item(lesson=bad)])
    with pytest.raises(DataError):
        check_against(_base_item(), [_base_item(pair=bad)])

    idx = AcceptedIndex()
    with pytest.raises(DataError):
        idx.add(_base_item(id=bad))
    with pytest.raises(DataError):
        idx.add(_base_item(lesson=bad))
    with pytest.raises(DataError):
        idx.check(_base_item(id=bad))
    with pytest.raises(DataError):
        idx.check(_base_item(lesson=bad))
    with pytest.raises(DataError):
        idx.add("not-a-dict")
    with pytest.raises(DataError):
        idx.check("not-a-dict")
    with pytest.raises(DataError):
        idx.check_traces("not-a-dict")
    with pytest.raises(DataError):
        check_not_from_traces("not-a-dict", [])
