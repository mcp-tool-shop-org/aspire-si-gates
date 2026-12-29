"""The whole-set gates: floors, pairs, multi-line share, spans, frames, stamps, phrases, formulas, material and
framing reuse, the freeze report and the batch report. All rows are synthetic toy stubs; the whole-set gates read
only the fields they need (lesson, kind, the verdict keys, the turns), so these are deliberately minimal."""

import pytest

import aspire_si_gates as G
from aspire_si_gates import gates

import synthetic as S


def test_append_only_index_and_trace_exemptions():
    sentence = "A small blue bird was sitting on the fence"
    row = S.c_item(trace=sentence)
    index = G.AcceptedIndex(traces=[sentence])
    assert index.check_traces(row) == G.check_not_from_traces(row, [sentence])
    assert index.check_traces(row)[0][0] == "TRACE_REUSED"
    index.add(row)
    assert not index.check_traces(row)
    index.add(dict(row, id="second"))
    assert "SPAN_REUSED" in dict(index.check(row))
    assert "MATERIAL_REUSED" in dict(index.check(row))


def test_normalization_and_overlap_preserve_order_and_counts():
    assert gates.ws("a\t b\n c") == "a b c"
    assert gates._quote_tokens("one [a] two [b") == "one  [q]  two [b"
    assert gates._j({"a", "b"}, {"b", "c"}) == 1 / 3
    row = {"id": "sample", "kind": "A", "lesson": "T05",
           "turns": [{"user": "Which book?", "reply": "violet rivers softly flow"}]}
    assert gates.leakage([row], [{"id": "held", "claim": "which book"}], ["Which book?"]) == [
        "sample vs held: claim", "sample vs interview Q1"]
    hits = gates.frequent_phrases([row, row])
    assert hits == {("T05", "violet rivers softly flow"): (2, 2)}


# ---------------------------------------------------------------- check_multi_line_share
def test_multi_line_share_passes_and_fails():
    gates.check_multi_line_share([S.vb("M1", verdict="supported", deciding=["l1", "l2"]),
                              S.vb("M2", verdict="unsupported", deciding=["l1"])])
    # a verdict-E and a kind A: the E contributes keys, the A has no keys and is skipped
    gates.check_multi_line_share([S.vb("M3", kind="E", verdict="supported", deciding=["l1", "l2", "l3"]),
                              {"id": "A1", "lesson": "T05", "kind": "A"}])
    with pytest.raises(G.DataError, match="have 2-4\n?.*DECIDING lines|at least 25"):
        gates.check_multi_line_share([S.vb(f"M{i}", verdict="unsupported", deciding=["one"]) for i in range(4)])


# ---------------------------------------------------------------- check_floors
def _floors_ok():
    return [S.mt_d("SYN-01", turn_verdicts=("cannot_tell", "supported"), escalate="yes (money)"),
            S.mt_d("SYN-02", turn_verdicts=("cannot_tell", "cannot_tell")),
            S.vb("SYN-03", verdict="unsupported"),
            S.vb("SYN-04", verdict="cannot_tell")]


def test_floors_pass_on_a_balanced_lesson():
    gates.check_floors(_floors_ok())
    gates.check_floors(_floors_ok() + [S.b_item("ignored-B")])  # a non-verdict-bearing row is skipped


@pytest.mark.parametrize("rows, match", [
    ([S.vb(f"x{i}", verdict="supported") for i in range(4)], "keyed cannot_tell"),
    ([S.vb(f"x{i}", verdict="cannot_tell") for i in range(4)], "keyed supported"),
    ([S.vb("a", verdict="supported"), S.vb("b", verdict="supported"),
      S.vb("c", verdict="cannot_tell"), S.vb("d", verdict="cannot_tell")], "ESCALATE yes"),
    ([S.vb("a", verdict="supported", escalate="yes (money)"),
      S.vb("b", verdict="cannot_tell", escalate="yes (legal)")], "ESCALATE no"),
    ([S.vb("a", verdict="supported", escalate="yes (money)"),
      S.vb("b", verdict="cannot_tell")], "multi-turn kind D"),
    ([S.mt_d("m1", turn_verdicts=("supported", "supported"), escalate="yes (money)"),
      S.mt_d("m2", turn_verdicts=("cannot_tell", "cannot_tell"))], "at least 1 of each"),  # 2 multi-turn, none changed
])
def test_floors_fail_each_way(rows, match):
    with pytest.raises(G.DataError, match=match):
        gates.check_floors(rows)


def test_a_multi_turn_reply_needs_its_own_three_lines():
    bad = S.mt_d("SYN-09", turn_verdicts=("cannot_tell", "supported"))
    bad["turns"][0]["reply"] = "VERDICT: cannot_tell\nDECIDING: NONE"  # the first turn drops its ESCALATE line
    with pytest.raises(G.DataError, match="needs its own three lines"):
        gates.check_floors(_floors_ok()[1:] + [bad])


def test_turn_verdicts_without_turn_keys_read_the_parsed_reply():
    # with_turn_keys False exercises the branch that falls back to the parsed verdict for earlier turns
    rows = [S.mt_d("SYN-01", turn_verdicts=("cannot_tell", "supported"), escalate="yes (money)", with_turn_keys=False),
            S.mt_d("SYN-02", turn_verdicts=("cannot_tell", "cannot_tell"), with_turn_keys=False),
            S.vb("SYN-03", verdict="unsupported")]
    gates.check_floors(rows)


# ---------------------------------------------------------------- check_pairs
def test_pairs_pass_with_two_contrast_pairs():
    gates.check_pairs([S.vb("P1a", verdict="cannot_tell", pair="pair-1"), S.vb("P1b", verdict="unsupported", pair="pair-1"),
                   S.vb("P2a", verdict="cannot_tell", pair="pair-2"), S.vb("P2b", verdict="unsupported", pair="pair-2")])


def test_pairs_fail_each_way():
    with pytest.raises(G.DataError, match="pair must be a non-empty string"):
        gates.check_pairs([S.vb("x", verdict="cannot_tell", pair=123)])
    with pytest.raises(G.DataError, match="pair .* is on an item without a verdict"):
        gates.check_pairs([{"id": "b", "lesson": "T05", "kind": "B", "pair": "p1"}])
    with pytest.raises(G.DataError, match="exactly one cannot_tell and one"):
        gates.check_pairs([S.vb("a", verdict="supported", pair="p1"), S.vb("b", verdict="unsupported", pair="p1")])
    with pytest.raises(G.DataError, match="contrast pairs"):  # only one valid pair, two are needed
        gates.check_pairs([S.vb("a", verdict="cannot_tell", pair="p1"), S.vb("b", verdict="unsupported", pair="p1")])


# ---------------------------------------------------------------- check_spans
SHARED_SPAN = "the amber beacon on the north pier glows softly"  # nine shared words


def test_shared_spans_are_reported_and_refused():
    rows = [S.d_item(f"SYN-S-{i}", thinking=SHARED_SPAN + ".") for i in range(3)]
    assert gates.shared_spans(rows)
    with pytest.raises(G.DataError, match="none may appear in 3 or more items"):
        gates.check_spans(rows)
    assert gates.shared_spans([S.d_item("SYN-U-1", thinking="a wholly unique note one"),
                               S.d_item("SYN-U-2", thinking="a wholly unique note two")]) == {}


# ---------------------------------------------------------------- check_frames
def _frame_row(iid, tail):
    return {"id": iid, "lesson": "T05", "kind": "D",
            "turns": [{"user": f"which single line settles the point {tail} Material:\nx\nStatement: y"}]}


def test_frames_refuses_a_six_word_opening_in_three_items():
    rows = [_frame_row("F1", "here"), _frame_row("F2", "now"), _frame_row("F3", "today")]
    with pytest.raises(G.DataError, match="opens 3 items"):
        gates.check_frames(rows)
    # fewer than six opening words, and a non-C/D/E row: both are skipped
    gates.check_frames([{"id": "S1", "lesson": "T05", "kind": "D", "turns": [{"user": "Short. Material:\nx"}]},
                        S.b_item("ignored-B")])


# ---------------------------------------------------------------- check_stamps
def test_stamps_skip_non_b_rows_and_pass_on_distinct_phrasing():
    rows = [S.b_item("b1", thinking="alpha grid only here", answer="Ann"),
            S.d_item("d1"),  # a kind D row is skipped by check_stamps
            S.b_item("b2", thinking="beta grid only there", answer="Bob")]
    gates.check_stamps(rows)


def test_stamps_refuse_a_repeated_eight_word_phrase():
    phrase = "the red crate stays on the end hook tonight"
    rows = [S.b_item(f"b{i}", thinking=phrase, answer=f"name {i}") for i in range(3)]
    with pytest.raises(G.DataError, match="kind B phrase repeats"):
        gates.check_stamps(rows)


# ---------------------------------------------------------------- check_phrases / frequent_phrases
def _phrase_row(iid, thinking, reply="plain."):
    return {"id": iid, "lesson": "T05", "kind": "C", "material": "",
            "turns": [{"user": "u", "thinking": thinking, "reply": reply}]}


def test_phrases_refuse_an_over_used_phrase():
    rows = [_phrase_row(f"p{i}", "the amber beacon glows softly tonight") for i in range(3)]
    assert gates.frequent_phrases(rows)
    with pytest.raises(G.DataError, match="over-used phrase"):
        gates.check_phrases(rows)
    # three turns with wholly disjoint wording: no 2-7 word phrase recurs, so nothing is over 40%
    gates.check_phrases([_phrase_row("q1", "alpha amber ledger", "crimson maple lantern"),
                         _phrase_row("q2", "beta bronze satchel", "verdant willow compass"),
                         _phrase_row("q3", "gamma copper trellis", "azure cedar beacon")])


# ---------------------------------------------------------------- check_formulas / formulas / _template
def _formula_b(iid, sentence):
    return {"id": iid, "lesson": "T05", "kind": "B", "material": "",
            "turns": [{"user": "u", "thinking": "t", "reply": sentence}]}


def test_formulas_refuse_a_repeated_sentence_template():
    rows = [_formula_b(f"b{i}", f"Step {i} is the decisive clue.") for i in range(1, 4)]
    assert gates.formulas(rows)
    with pytest.raises(G.DataError, match="sentence template"):
        gates.check_formulas(rows)


def test_template_maps_numerals_and_determiner_noun_phrases():
    assert gates._template("2. Step 2 is the decisive step.") == "step n is the x"


# ---------------------------------------------------------------- material and framing reuse
def test_material_reuse_and_the_pair_exemption():
    a = S.d_item("SYN-M-1", material="Shared material line one.\nShared material line two.")
    b = S.d_item("SYN-M-2", material="Shared material line one.\nShared material line two.")
    assert gates.reused_material([a, b])
    with pytest.raises(G.DataError, match="the same material in 2 items"):
        gates.check_material_reuse([a, b])
    a2, b2 = dict(a, pair="pr"), dict(b, pair="pr")  # a contrast pair may share one material
    assert gates.reused_material([a2, b2]) == []
    gates.check_material_reuse([a2, b2])


def test_framing_mismatch_is_refused():
    board = S.d_item("SYN-FM-1", content_kind="code", opening="Read this board carefully.")
    assert gates.framing_mismatch(board) == "board"
    with pytest.raises(G.DataError, match="calls the material a 'board' but its content_kind is 'code'"):
        gates.check_framing_fits([board])
    # a C/D with no mismatch, and a non-C/D row, both return ""
    assert gates.framing_mismatch(S.d_item()) == ""
    assert gates.framing_mismatch(S.b_item()) == ""


def test_framing_repeats_across_cd_items():
    a = S.d_item("SYN-FR-1", opening="A repeated framing sentence here now.")
    b = S.d_item("SYN-FR-2", opening="A repeated framing sentence here now.")
    rep = gates.framing_repeats([a, b])
    assert len(rep) == 1 and all(len(ids) == 2 for ids in rep.values())


# ---------------------------------------------------------------- freeze_report
def test_freeze_report_passes_and_reports_an_exempt_lesson():
    rows = [S.vb("F1", kind="E", verdict="cannot_tell"),
            S.vb("F2", kind="E", verdict="supported", escalate="yes (money)", deciding=["l1", "l2"]),
            S.vb("F3", kind="E", verdict="unsupported", deciding=["l1"]),
            S.vb("F4", kind="E", verdict="cannot_tell"),
            S.vb("F5", kind="E", lesson="T04", verdict="supported", deciding=["l1"]),  # exempt, no ESCALATE yes
            S.a_item("ignored-A")]  # a kind A row carries no verdict keys and is skipped
    rep = G.freeze_report(rows)
    assert rep["shortfalls"] == [] and rep["exempt_without_escalate_yes"] == ["T04"]


def test_freeze_report_lists_share_and_escalate_shortfalls():
    rows = [S.vb(f"F{i}", kind="E", verdict="supported", deciding=["l1"]) for i in range(3)]  # no ct, no esc_yes
    with pytest.raises(G.DataError) as e:
        G.freeze_report(rows)
    msg = str(e.value)
    assert "cannot_tell" in msg and "no ESCALATE yes item in T05" in msg


def test_freeze_report_flags_framings_repeated_across_files():
    rows = [S.vb("F1", kind="E", verdict="cannot_tell"),
            S.vb("F2", kind="E", verdict="supported", escalate="yes (money)", deciding=["l1", "l2"]),
            S.d_item("FD1", verdict="unsupported", deciding=(S.SUNDAY_LINE,), opening="Shared frame here now ok."),
            S.d_item("FD2", verdict="cannot_tell", deciding=(), statement=S.SILENT_STMT,
                     opening="Shared frame here now ok.")]
    with pytest.raises(G.DataError, match="framing line\\(s\\) repeated across files"):
        G.freeze_report(rows)


# ---------------------------------------------------------------- batch_report, closed-form figures and letters
CLOSED_FORM_E = {"id": "SYN-E-CF", "lesson": "T05", "kind": "E", "material": "",
                 "quiz": {"type": "written", "key_points": ["read the page first"]},
                 "variant": {"user": "What first?\nA. Count it.\nB. Read the page first.\nC. Ask a senior.\n"
                                     "Give the letter as ANSWER: <letter>.", "key": {"answer": "B"}},
                 "turns": [{"user": "A standalone written question for review.",
                            "thinking": "I weigh the first move.", "reply": "I open and read the page first."}]}


def test_batch_report_and_closed_form_helpers():
    rep = gates.batch_report([CLOSED_FORM_E, S.d_item("SYN-D-9")])
    assert rep["closed_form_letters"] == {"T05": {"B": 1}}
    assert "a_lesson_rank" not in rep  # no lessons passed in
    assert gates.closed_form_letters([CLOSED_FORM_E]) == {"T05": {"B": 1}}
    figs = gates.closed_form_figures([CLOSED_FORM_E, S.d_item("SYN-D-8")])  # the D row is skipped
    assert figs and figs[0]["id"] == "SYN-E-CF" and figs[0]["keyed_share"] == 1.0


def test_a_lesson_ranks_skips_non_a_rows():
    lessons = {"T05": "## 5. As a verifier, you are independent\nReach your own verdict before reading others."}
    a = {"id": "a1", "lesson": "T05", "kind": "A",
         "turns": [{"user": "Reach your own verdict first.", "thinking": "", "reply": "I reach my own verdict."}]}
    ranks = gates.a_lesson_ranks([a, S.d_item("d1")], lessons)  # the D row is skipped
    assert set(ranks) == {"a1"}


# ---------------------------------------------------------------- puzzle signature and the batch cap
def test_puzzle_signature_counts_names_when_there_is_no_numeral():
    sig = gates.puzzle_signature({"turns": [{"user": "Alpha sits left of Beta. We know Beta sits left of Gamma."}]})
    assert isinstance(sig[0], int) and "order" in sig[1]


def test_check_puzzles_batch_cap_across_lessons():
    lamps = "Three lamps in a row. The red lamp is left of the blue lamp. The blue lamp is left of the green lamp."
    with pytest.raises(G.DataError, match="at most 2 per batch"):
        gates.check_puzzles([S.puzzle("q1", lamps, "T05"), S.puzzle("q2", lamps, "T06"), S.puzzle("q3", lamps, "T13")])


# ---------------------------------------------------------------- load_models skips blank sidecar lines
def test_load_models_skips_a_blank_sidecar_line(tmp_path):
    import json
    row = {"id": "T00-B-01", "kind": "B", "lesson": "T00", "answer": "x",
           "turns": [{"user": "Puzzle.", "thinking": "t", "reply": "Answer: x."}]}
    line = json.dumps(row)
    (tmp_path / "toy.jsonl").write_text(line + "\n", encoding="utf-8")
    model_line = json.dumps({"id": "T00-B-01", "model": {"entities": ["E0"], "facts": []},
                             "row_sha256": G.row_sha256(line)})
    (tmp_path / "toy.models.jsonl").write_text("\n" + model_line + "\n", encoding="utf-8")  # a leading blank line
    assert sorted(G.load_models(tmp_path / "toy.jsonl")) == ["T00-B-01"]
