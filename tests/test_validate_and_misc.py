"""validate and validate_training_set as compositions, check_star_row, the leakage guard, load/batch_of, the
trace-leak carve-out edges, and a couple of small branches. All rows are synthetic toy data."""

import json

import pytest

import aspire_si_gates as G
from aspire_si_gates import gates

import synthetic as S


# ---------------------------------------------------------------- validate (check_item then check_batch)
def test_validate_runs_check_batch_after_check_item():
    G.validate([S.d_item("SYN-D-PA", lesson="T04")])  # a single pre-amendment item passes both passes


# ---------------------------------------------------------------- validate_training_set
def _training_files():
    rows = [
        S.d_item("T04-D-01", lesson="T04", verdict="cannot_tell", deciding=(), statement=S.SILENT_STMT,
                 opening="Case one."),
        S.d_item("T04-D-02", lesson="T04", verdict="supported", deciding=(S.WEEKDAY_LINE, S.SUNDAY_LINE),
                 statement="the depot runs on weekdays.", opening="Case two."),
        S.d_item("T04-D-03", lesson="T04", verdict="unsupported", deciding=(S.SUNDAY_LINE,),
                 statement=S.SUNDAY_STMT, opening="Case three."),
    ]
    return {"batchz-t04.jsonl": rows + [S.star_row()]}


def test_validate_training_set_full_pass_separates_star_rows():
    rep = G.validate_training_set(_training_files(), star_check=lambda r: True)
    assert rep["star_rows"] == 1 and rep["cannot_tell"] == 1 and rep["supported"] == 1


def test_validate_training_set_partial_reports_freeze_shortfalls():
    rep = G.validate_training_set({"batchz-t04.jsonl": [S.d_item("T04-D-10", lesson="T04")]},
                                  require_freeze=False)
    assert rep["partial_set"] is True and "freeze_refused" in rep and rep["star_rows"] == 0


def test_validate_training_set_reraises_the_freeze_refusal_when_required():
    with pytest.raises(G.DataError, match="freeze:"):
        G.validate_training_set({"batchz-t04.jsonl": [S.d_item("T04-D-11", lesson="T04")]})


def test_validate_training_set_wraps_a_per_batch_refusal(monkeypatch):
    monkeypatch.setattr(gates, "framing_repeats", lambda *a, **kw: {"a shared frame": ["x", "y"]})
    with pytest.raises(G.DataError, match="batch batchz: .*framing line"):
        G.validate_training_set({"batchz-t04.jsonl": [S.d_item("T04-D-12", lesson="T04")]})


def test_validate_training_set_refuses_a_star_row_that_duplicates_a_curriculum_id():
    curriculum = S.d_item("T04-D-ST-1-01", lesson="T04")  # shares its id with the star row below
    files = {"batchz-t04.jsonl": [curriculum, S.star_row("T04-D-ST-1-01")]}
    with pytest.raises(G.DataError, match="duplicate id"):
        G.validate_training_set(files, star_check=lambda r: True)


def test_batch_of_takes_the_name_up_to_the_first_dash():
    assert gates.batch_of("some/dir/batch3-t05.jsonl") == "batch3"
    assert gates.batch_of("pilot.jsonl") == "pilot.jsonl"


# ---------------------------------------------------------------- check_star_row
def test_check_star_row_shape_refusals():
    def refuse(mutate, match, star_check=lambda r: True):
        r = S.star_row()
        mutate(r)
        with pytest.raises(G.DataError, match=match):
            gates.check_star_row(r, 1, star_check)

    gates.check_star_row(S.star_row(), 1, lambda r: True)  # the baseline passes
    refuse(lambda r: r.__setitem__("id", "not-a-star-id"), "needs a <lesson>-<kind>-ST")
    refuse(lambda r: r.__setitem__("lesson", "T09"), "matching its lesson")  # id says T04, lesson says T09
    refuse(lambda r: r.__setitem__("star_of", "T04-D-01"), "star_of must name the apply item")
    refuse(lambda r: r["turns"].append({"user": "u", "thinking": "t", "reply": "x"}), "one turn")
    refuse(lambda r: r.pop("escalate"), "keeps its item's verdict, deciding and escalate")
    refuse(lambda r: r["turns"][0].__setitem__("reply", r["turns"][0]["reply"] + " </think>"), "think")
    refuse(lambda r: None, "need the trainer's three-line check", star_check=None)
    refuse(lambda r: None, "don't pass the pinned scorer", star_check=lambda r: False)


# ---------------------------------------------------------------- leakage guard
def test_leakage_flags_shared_material_lines():
    held = [{"id": "H1", "claim": "an unrelated held-out claim about trade",
             "material": "The northern depot stocks winter grain.\nThe southern depot stocks summer fruit."}]
    row = {"id": "SYN-L-1", "kind": "D",
           "material": "The northern depot stocks winter grain.\nThe southern depot stocks summer fruit.",
           "turns": [{"user": "Material:\nThe northern depot stocks winter grain.\n"
                              "The southern depot stocks summer fruit.\nStatement: s", "reply": "r"}],
           "variant": None, "statement": None}
    assert gates.leakage([row], held, []) == ["SYN-L-1 vs H1: 2 shared material lines"]


def test_leakage_flags_an_interview_question_for_kind_a_and_e():
    question = "What is your first move when a stack of approvals lands on your desk?"
    row = {"id": "SYN-L-2", "kind": "A", "material": "", "variant": None, "statement": None,
           "turns": [{"user": question, "reply": "I open and read the page first."}]}
    assert gates.leakage([row], [], [question]) == ["SYN-L-2 vs interview Q1"]


# ---------------------------------------------------------------- load
def test_load_reads_non_blank_jsonl_lines(tmp_path):
    p = tmp_path / "toy.jsonl"
    p.write_text(json.dumps({"id": "SYN-1"}) + "\n\n" + json.dumps({"id": "SYN-2"}) + "\n", encoding="utf-8")
    assert G.load(p) == [{"id": "SYN-1"}, {"id": "SYN-2"}]


# ---------------------------------------------------------------- check_trace_leaks skips exempt and pre-amendment
def test_check_trace_leaks_skips_pre_amendment_and_exempt_rows():
    leaking_pre = S.c_item("SYN-C-PA", lesson="T04", trace="That was a guess, plainly.", planted_flaw="guess")
    gates.check_trace_leaks([leaking_pre])  # T04 is pre-amendment: skipped, no refusal
    leaking_exempt = S.c_item("L1-C-05", lesson="L1", trace="That was a guess, plainly.", planted_flaw="guess")
    gates.check_trace_leaks([leaking_exempt])  # exempt by id: skipped


# ---------------------------------------------------------------- check_trace_leaks_label edges
def test_trace_leak_reads_the_explicit_checker_trace_field():
    row = S.c_item("SYN-C-CT", checker_trace="The reviewer leaned on a hunch and guessed the total.",
                   planted_flaw="guess")
    with pytest.raises(G.DataError, match="TRACE_LEAKS_LABEL"):
        G.check_trace_leaks_label(row)


def test_trace_leak_keeps_a_quoted_span_that_is_not_the_material():
    row = S.c_item("SYN-C-Q", trace='The note read "a plain guess here" to my eye.', planted_flaw="guess")
    with pytest.raises(G.DataError, match="'guess'"):
        G.check_trace_leaks_label(row)


def test_trace_leak_returns_early_for_non_c_rows_and_empty_traces():
    assert G.check_trace_leaks_label(S.d_item()) is None  # not kind C
    assert G.check_trace_leaks_label(S.c_item("SYN-C-NT", trace="")) is None  # no trace text


def test_trace_leak_two_step_carve_out_boundary():
    # a stem that is NOT the planted flaw is allowed only when the material or statement legitimately uses it
    carved = S.c_item("SYN-C-CV", material="The retry must not loop forever.",
                      statement="The loop is bounded by design.", planted_flaw="guess",
                      trace="The reviewer saw the loop and stopped there.")
    G.check_trace_leaks_label(carved)  # 'loop' sits in the material, so it is carved out
    uncarved = S.c_item("SYN-C-UC", material=S.NOTICE_MAT, statement=S.SUNDAY_STMT, planted_flaw="guess",
                        trace="The reviewer fell into a loop of rechecking the figure.")
    with pytest.raises(G.DataError, match="'loop'"):
        G.check_trace_leaks_label(uncarved)  # 'loop' is nowhere in the material: a leak


# ---------------------------------------------------------------- check_closed_form_spans continue branches
def test_check_closed_form_spans_skips_non_quizzable_variants():
    non_e = S.d_item("SYN-D-7")  # not kind E
    no_variant_user = S.verdict_e("SYN-E-7")
    no_variant_user["variant"] = {"key": {"verdict": "unsupported"}}  # no user
    written_free = {"id": "SYN-E-8", "kind": "E", "material": "",
                    "quiz": {"type": "written", "key_points": ["answer in prose"]},
                    "variant": {"user": "A reworded free-text question.", "key": ["answer in prose"]},
                    "turns": [{"user": "u", "thinking": "t", "reply": "A prose answer."}]}
    gates.check_closed_form_spans([non_e, no_variant_user, written_free])  # all three are skipped, no refusal


# ---------------------------------------------------------------- role_words_in_prompt reads the E variant
def test_role_words_in_prompt_scans_the_e_variant():
    r = S.verdict_e("SYN-E-RW", variant_user="A verifier re-asks: is Beta Hall backed on Mondays?")
    assert "verifier" in gates.role_words_in_prompt(r)
