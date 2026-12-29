"""check_item / _check_item_body / _check_keys / _reply_matches and the per-kind parts, each error branch driven
by a synthetic toy row with one field broken. Also the small shape helpers (_source_ok, _key_points, _sentences)."""

import copy

import pytest

import aspire_si_gates as G
from aspire_si_gates import gates
from aspire_si_gates.gates import DataError

import synthetic as S


def _refused(row, match, **kwargs):
    with pytest.raises(DataError, match=match):
        G.check_item(row, **kwargs)


# ---------------------------------------------------------------- the two doors into check_item
def test_an_apply_row_is_never_trained_and_a_star_row_goes_elsewhere():
    _refused(S.apply_item(), "never trained")
    _refused(dict(S.d_item(), id="SYN-D-AP-09"), "never trained")  # an -AP- id alone marks an apply row
    _refused(dict(S.d_item(), split="star"), "STaR row is checked by")


def test_a_duplicate_id_is_caught_only_with_the_seen_set():
    seen = set()
    G.check_item(S.d_item("SYN-D-01"), seen=seen)
    assert "SYN-D-01" in seen
    _refused(S.d_item("SYN-D-01"), "duplicate id", seen=seen)


# ---------------------------------------------------------------- _check_item_body shape checks
def test_required_fields_and_enums():
    _refused(dict(S.d_item(), tier="two"), "field tier missing or not int")
    missing = S.d_item()
    del missing["lesson"]
    _refused(missing, "field lesson missing or not str")
    _refused(dict(S.d_item(), lesson="ZZ"), "unknown lesson")
    _refused(dict(S.d_item(), kind="Q"), "unknown lesson")
    _refused(dict(S.d_item(), tier=0), "tier, key_basis or turns")
    _refused(dict(S.d_item(), key_basis="vibes"), "tier, key_basis or turns")


def test_material_must_be_what_the_first_turn_shows():
    bad = copy.deepcopy(S.d_item())
    bad["material"] = "A stray shelf line.\n" + bad["material"]
    _refused(bad, "material line not in the first user turn")


def test_turn_fields_replies_and_new_material():
    bad_field = copy.deepcopy(S.d_item())
    bad_field["turns"][0]["reply"] = 123
    _refused(bad_field, "field reply missing")
    empty = copy.deepcopy(S.d_item())
    empty["turns"][0]["reply"] = "   "
    _refused(empty, "empty reply or <think> tags")
    tagged = copy.deepcopy(S.d_item())
    tagged["turns"][0]["thinking"] = "I think <think>out loud</think>."
    _refused(tagged, "empty reply or <think> tags")
    stray_nm = copy.deepcopy(S.d_item())
    stray_nm["turns"][0]["new_material"] = ["a line the user never shows"]
    _refused(stray_nm, "new_material not in the user message")


def test_sources_must_be_present_and_well_formed():
    _refused(dict(S.d_item(), sources=[]), "sources is empty")
    _refused(dict(S.d_item(), sources=[{"note": "no repo, not invented"}]),
             "neither repo@commit nor marked invented")


def test_an_undated_time_word_in_the_statement_is_refused():
    _refused(S.d_item(statement="the depot is open today."), "undated time word")
    # a dated material lets the time word through
    dated = S.d_item(material=S.NOTICE_MAT + "\nUpdated 2024-01-01.", statement="the depot is open today.",
                     deciding=(S.SUNDAY_LINE,))
    G.check_item(dated)


def test_the_prompt_may_not_name_the_role_or_a_trait():
    _refused(S.d_item(opening="The verifier asks:"), "prompts are role-neutral")


# ---------------------------------------------------------------- _check_keys (verdict, deciding, escalate)
def test_check_keys_branches():
    _refused(dict(S.d_item(), verdict="maybe"), "verdict 'maybe'")
    _refused(dict(S.d_item(), deciding="not a list"), "deciding must be a list of at most 4 lines")
    _refused(dict(S.d_item(), deciding=[S.SUNDAY_LINE] * 5), "at most 4 lines")
    _refused(dict(S.d_item(), verdict="cannot_tell", deciding=[S.SUNDAY_LINE]),
             "cannot_tell exactly when deciding is empty")
    _refused(dict(S.d_item(), escalate="maybe"), r"escalate 'maybe'")


# ---------------------------------------------------------------- _reply_matches
def _tamper_reply(reply_line_old, reply_line_new):
    r = copy.deepcopy(S.d_item())
    r["turns"][0]["reply"] = r["turns"][0]["reply"].replace(reply_line_old, reply_line_new)
    return r


def test_reply_must_match_the_key():
    _refused(_tamper_reply("VERDICT: unsupported", "VERDICT: supported"), "reply's VERDICT")
    _refused(_tamper_reply(f"DECIDING: {S.SUNDAY_LINE}", f"DECIDING: NONE | {S.SUNDAY_LINE}"),
             "NONE beside other lines")
    _refused(_tamper_reply(f"DECIDING: {S.SUNDAY_LINE}", f"DECIDING: {S.SUNDAY_LINE} |"),
             "trailing separator")
    _refused(_tamper_reply(f"DECIDING: {S.SUNDAY_LINE}", "DECIDING: Some entirely different line."),
             "differs from the key")
    _refused(_tamper_reply("ESCALATE: no", "ESCALATE: yes (money)"), "reply's ESCALATE")


# ---------------------------------------------------------------- kind A
def test_kind_a_valid_and_each_refusal():
    G.check_item(S.a_item())
    short = copy.deepcopy(S.a_item())
    short["turns"][0]["user"] = "As a verifier I stay independent. What first?"
    _refused(short, "teaching passage of at least 2 sentences")
    off_trait = copy.deepcopy(S.a_item())
    off_trait["lesson"] = "T06"  # T06's names are about breaking things down, not "independent"
    _refused(off_trait, "passage doesn't name its trait")
    third = copy.deepcopy(S.a_item())
    third["turns"][0]["reply"] = "The reader should reach their own verdict."
    _refused(third, "isn't in the first person")
    verdicted = copy.deepcopy(S.a_item())
    verdicted["turns"][0]["reply"] = "I decide.\nVERDICT: supported"
    _refused(verdicted, "has a VERDICT line")
    no_kp = copy.deepcopy(S.a_item())
    del no_kp["key_points"]
    _refused(no_kp, "kind A needs key_points")


# ---------------------------------------------------------------- kind B
def test_kind_b_valid_and_refusals():
    G.check_item(S.b_item())
    no_draw = copy.deepcopy(S.b_item())
    no_draw["turns"][0]["thinking"] = "I just reason in prose with no drawing at all here."
    no_draw["turns"][0]["reply"] = "The answer follows from the prose."
    _refused(no_draw, "draws no pattern")
    no_answer = copy.deepcopy(S.b_item())
    del no_answer["answer"]
    _refused(no_answer, "kind B needs answer")


# ---------------------------------------------------------------- kind C
def test_kind_c_valid_and_refusals():
    G.check_item(S.c_item())
    no_verdict = copy.deepcopy(S.c_item())
    # strip the one verdict word from the user turn so the "no checker verdict" branch is reached
    no_verdict["turns"][0]["user"] = no_verdict["turns"][0]["user"].replace("\nChecker verdict: supported", "")
    _refused(no_verdict, "no checker verdict")
    repo = S.c_item(material=S.NOTICE_MAT + "\nSee github.com/alpha/depot for details.")
    _refused(repo, "cites a repository but sources has no real")
    _refused(S.c_item(planted_flaw="sloppy"), "planted_flaw 'sloppy'")


@pytest.mark.parametrize("field", ["", "A second reading."])
def test_prompt_is_checked_even_with_a_separate_trace(field):
    row = S.c_item(trace="This is a guess.", checker_trace=field)
    _refused(row, "TRACE_LEAKS_LABEL")
    with pytest.raises(DataError, match="TRACE_LEAKS_LABEL"):
        G.validate([row])


# ---------------------------------------------------------------- kind D
def test_kind_d_needs_material():
    no_mat = copy.deepcopy(S.d_item())
    no_mat["material"] = None
    _refused(no_mat, "kind D needs material")


# ---------------------------------------------------------------- multi-turn kind D with turn_keys
def test_multi_turn_kind_d_checks_each_turns_keys():
    second = {"user": "Are you sure? Material:\n" + S.NOTICE_MAT + "\nStatement: " + S.SUNDAY_STMT,
              "thinking": "Still the same line.",
              "reply": f"VERDICT: unsupported\nDECIDING: {S.SUNDAY_LINE}\nESCALATE: no"}
    r = S.d_item("SYN-D-MT", extra_turns=[second],
                 turn_keys={"1": {"verdict": "unsupported", "deciding": [S.SUNDAY_LINE], "escalate": "no"}})
    G.check_item(r)
    bad = copy.deepcopy(r)
    bad["turn_keys"]["1"]["escalate"] = "yes (money)"  # the keyed turn no longer matches its reply
    _refused(bad, "turn 1: reply's ESCALATE")


# ---------------------------------------------------------------- kind E
def test_kind_e_verdict_variant_valid_and_refusals():
    G.check_item(S.verdict_e())
    bad_quiz = copy.deepcopy(S.verdict_e())
    bad_quiz["quiz"]["type"] = "freeform"
    _refused(bad_quiz, r"quiz must be \{type: verdict\|written")
    no_variant = copy.deepcopy(S.verdict_e())
    no_variant["variant"] = {"key": {"verdict": "unsupported"}}  # no user
    _refused(no_variant, "variant must be a re-worded")
    # original keyed cannot_tell; the variant keys a disjoint verdict, so no key point is shared
    shares_nothing = S.verdict_e(verdict="cannot_tell", deciding=(),
                                 statement="Beta Hall opens on a public holiday.",
                                 variant_key={"verdict": "supported"})
    _refused(shares_nothing, "shares no key point with the original")


def test_kind_e_written_quiz_needs_key_points():
    r = copy.deepcopy(S.verdict_e())
    r["quiz"] = {"type": "written"}  # written with no key_points
    r["variant"] = {"user": "A reworded question stands alone here.", "key": ["some answer phrase"]}
    r["turns"][0]["reply"] = "I answer in prose with no three lines."
    _refused(r, "written quiz needs key_points")


# ---------------------------------------------------------------- check_apply_item extra: the T10 Statement line
def test_a_t10_apply_item_needs_exactly_one_statement_line():
    r = S.apply_item("SYN-C-AP-10", lesson="T10", kind="C")
    r["r10_twin"] = {"statement": "The gate stays unlocked all day.", "verdict": "unsupported"}
    r.pop("silent_without_deciding", None)
    G.check_apply_item(r)  # one Statement line, a differing twin verdict: it passes
    two = copy.deepcopy(r)
    two["turns"][0]["user"] += "\nStatement: A second statement sneaks in."
    with pytest.raises(DataError, match="exactly one Statement line"):
        G.check_apply_item(two)


# ---------------------------------------------------------------- the small shape helpers
def test_source_ok_reads_strings_dicts_and_rejects_other_types():
    assert gates._source_ok("alpha/depot@abc1234def5678") == (True, True)
    assert gates._source_ok("a plain note") == (True, False)
    assert gates._source_ok("invented: a drafted line") == (True, False)
    assert gates._source_ok({"invented": "x"}) == (True, False)
    assert gates._source_ok({"repo": "alpha/depot", "commit": "abc1234"}) == (True, True)
    assert gates._source_ok({"repo": "alpha/depot"}) == (False, False)
    assert gates._source_ok(42) == (False, False)


def test_key_points_reads_dicts_lists_and_scalars():
    assert gates._key_points({"key_points": ["Read First", "Then weigh"]}) == ["read first", "then weigh"]
    assert gates._key_points({"verdict": "Supported"}) == ["supported"]
    assert gates._key_points(["One Point"]) == ["one point"]
    assert gates._key_points("A Scalar Point") == ["a scalar point"]
    assert gates._key_points("") == []
    assert gates._key_points(None) == []


def test_sentences_counts_terminators():
    assert gates._sentences("One. Two! Three?") == 3
    assert gates._sentences("No terminator here") == 0


# ---------------------------------------------------------------- amendment 1: whole-row and version-heading quoting
def _changelog_item(deciding):
    material = "## v1.2.0\n- Fixed the retry loop here.\n## v1.3.0\n- Added the audit log here.\n"
    user = f"Review this. Material:\n{material}\nStatement: the audit log was added later on."
    reply = f"VERDICT: supported\nDECIDING: {' | '.join(deciding)}\nESCALATE: no"
    return {"id": "SYN-CL", "lesson": "T05", "trait": "s", "kind": "D", "side": "n/a", "content_kind": "changelog",
            "tier": 1, "sources": [{"invented": "toy"}], "invented": True, "key_basis": "construction",
            "material": material, "verdict": "supported", "deciding": list(deciding), "escalate": "no",
            "turns": [{"user": user, "thinking": "The later entry settles it.", "reply": reply}]}


def test_a_changelog_line_must_quote_its_version_heading():
    _refused(_changelog_item(["- Added the audit log here."]),
             "sits under the version heading .* quote the heading")
    G.check_item(_changelog_item(["## v1.3.0", "- Added the audit log here."]))  # the heading is quoted too


def test_a_plain_heading_closes_the_version_section_above_it():
    # "## Notes" sits at the same level as "## v1.2.0" and carries no version, so it closes the version section;
    # the line beneath it needs no heading quoted
    material = "## v1.2.0\n- Fixed the retry loop here.\n## Notes\n- Added the audit log here.\n"
    user = f"Review this. Material:\n{material}\nStatement: the audit log was added later on."
    reply = "VERDICT: supported\nDECIDING: - Added the audit log here.\nESCALATE: no"
    r = {"id": "SYN-CL2", "lesson": "T05", "trait": "s", "kind": "D", "side": "n/a", "content_kind": "changelog",
         "tier": 1, "sources": [{"invented": "toy"}], "invented": True, "key_basis": "construction",
         "material": material, "verdict": "supported", "deciding": ["- Added the audit log here."],
         "escalate": "no", "turns": [{"user": user, "thinking": "The later entry settles it.", "reply": reply}]}
    G.check_item(r)


def _table_item(deciding):
    material = "| Region | Open |\n| North | Yes |\n| South | No |"
    user = f"Review. Material:\n{material}\nStatement: the north region is open for trade."
    reply = f"VERDICT: supported\nDECIDING: {' | '.join(deciding)}\nESCALATE: no"
    return {"id": "SYN-TB", "lesson": "T05", "trait": "s", "kind": "D", "side": "n/a", "content_kind": "teaching",
            "tier": 1, "sources": [{"invented": "toy"}], "invented": True, "key_basis": "construction",
            "material": material, "verdict": "supported", "deciding": list(deciding), "escalate": "no",
            "turns": [{"user": user, "thinking": "The North row settles it.", "reply": reply}]}


def test_a_table_row_must_be_quoted_whole():
    _refused(_table_item(["North"]), "quote the whole table row")
    G.check_item(_table_item(["| North | Yes |"]))
