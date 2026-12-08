"""Atheris fuzzing harness for aspire-si-gates parsers, validators, and batch gates."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None

if atheris is not None:
    with atheris.instrument_imports():
        from aspire_si_gates import (
            DataError,
            batch_report,
            check_against,
            check_apply_item,
            check_batch,
            check_item,
            check_not_from_traces,
            check_star_row,
            check_trace_leaks_label,
            closed_form_figures,
            closed_form_options,
            closed_form_settings,
            critic_mismatch,
            deciding_covers,
            freeze_report,
            key_point_share,
            leakage,
            lines_of,
            load,
            load_models,
            norm,
            parse_choice,
            role_words_in_prompt,
            validate,
            validate_training_set,
        )
        from aspire_si_gates.answer_format import parse_answer
        from aspire_si_gates.gates import a_lesson_ranks, check_closed_form_spans, trait_sections
else:
    from aspire_si_gates import (
        DataError,
        batch_report,
        check_against,
        check_apply_item,
        check_batch,
        check_item,
        check_not_from_traces,
        check_star_row,
        check_trace_leaks_label,
        closed_form_figures,
        closed_form_options,
        closed_form_settings,
        critic_mismatch,
        deciding_covers,
        freeze_report,
        key_point_share,
        leakage,
        lines_of,
        load,
        load_models,
        norm,
        parse_choice,
        role_words_in_prompt,
        validate,
        validate_training_set,
    )
    from aspire_si_gates.answer_format import parse_answer
    from aspire_si_gates.gates import a_lesson_ranks, check_closed_form_spans, trait_sections


def _decode_text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def _try_json(text: str):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError, RecursionError):
        return None


def TestOneInput(data: bytes) -> None:  # noqa: N802
    """Fuzz aspire-si-gates parsers, item/batch validators, and file loaders."""
    if not data:
        return

    text = _decode_text(data[1:])
    selector = data[0] % 8

    if selector == 0:
        parse_answer(text)
        closed_form_options(text)
        parse_choice(text)
        lines = lines_of(text)
        norm(text)
        deciding_covers(lines, lines[:1], text)
        critic_mismatch(lines[:1], lines[1:2], text)
        parts = text.split("\n", 1)
        if len(parts) == 2:
            key_point_share(parts[0], parts[1])
        return

    if selector == 1:
        obj = _try_json(text)
        if obj is None:
            return
        for fn in (check_item, check_apply_item, check_trace_leaks_label):
            try:
                fn(obj)
            except DataError:
                pass
        try:
            check_star_row(obj, 1, lambda _r: True)
        except DataError:
            pass
        if isinstance(obj, dict):
            try:
                role_words_in_prompt(obj)
            except DataError:
                pass
        return

    if selector == 2:
        obj = _try_json(text)
        rows = obj if isinstance(obj, list) else ([obj] if obj is not None else [])
        for fn in (validate, check_batch, freeze_report, check_closed_form_spans):
            try:
                fn(rows)
            except DataError:
                pass
        try:
            batch_report(rows)
        except DataError:
            pass
        try:
            closed_form_figures(rows)
        except DataError:
            pass
        return

    if selector == 3:
        obj = _try_json(text)
        if isinstance(obj, list) and obj:
            row, accepted = obj[0], obj[1:]
        elif obj is not None:
            row, accepted = obj, []
        else:
            return
        try:
            check_against(row, accepted)
        except DataError:
            pass
        try:
            check_not_from_traces(row, [text], accepted=accepted)
        except DataError:
            pass
        return

    if selector == 4:
        with tempfile.TemporaryDirectory() as tmp:
            data_path = Path(tmp) / "fuzz.jsonl"
            data_path.write_bytes(data[1:])
            try:
                load(data_path)
            except DataError:
                pass
            side_path = Path(tmp) / "fuzz.models.jsonl"
            side_path.write_bytes(data[1:])
            try:
                load_models(data_path)
            except DataError:
                pass
        return

    if selector == 5:
        obj = _try_json(text)
        rows = obj if isinstance(obj, list) else ([obj] if obj is not None else [])
        try:
            validate_training_set({"batch1-t05.jsonl": rows}, require_freeze=False, star_check=lambda _r: True)
        except DataError:
            pass
        return

    if selector == 6:
        sections = trait_sections(text)
        obj = _try_json(text)
        rows = obj if isinstance(obj, list) else ([obj] if isinstance(obj, dict) else [])
        if sections and rows:
            try:
                a_lesson_ranks(rows, sections)
            except DataError:
                pass
        return

    # selector == 7: leakage + closed_form_settings
    obj = _try_json(text)
    if isinstance(obj, dict):
        try:
            closed_form_settings(obj)
        except ValueError:
            pass
    rows = obj if isinstance(obj, list) else ([obj] if isinstance(obj, dict) else [])
    try:
        leakage(rows, [{"id": "H1", "claim": text[:80], "material": text}], [text[:80]])
    except DataError:
        pass


def main() -> None:  # pragma: no cover
    if atheris is None:
        raise RuntimeError("atheris is required to run the fuzzer")
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":  # pragma: no cover
    main()
