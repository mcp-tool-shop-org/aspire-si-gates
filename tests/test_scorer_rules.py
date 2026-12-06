"""The frozen scorer's deciding rules (scorer_rules.py), exercised directly: the critic's mismatch rule and the
coverage helpers a critic calls. All inputs are synthetic toy lines."""

from aspire_si_gates import scorer_rules as SR


def test_ident_is_the_identity_normaliser():
    assert SR.ident("A | B line") == "A | B line"  # the substring-of-material comparison uses it verbatim


def test_lines_of_reads_a_none_or_pipe_separated_deciding():
    assert SR.lines_of(None) == []
    assert SR.lines_of("") == []
    assert SR.lines_of("  NONE  ") == []
    assert SR.lines_of("none") == []
    assert SR.lines_of("first line | second line |  ") == ["first line", "second line"]
    assert SR.lines_of("only one") == ["only one"]


def test_deciding_ok_cannot_tell_is_exactly_empty():
    assert SR.deciding_ok([], [], [], "any material", "cannot_tell", SR.norm) is True
    assert SR.deciding_ok(["a line"], [], [], "any material", "cannot_tell", SR.norm) is False


def test_deciding_ok_needs_given_lines_for_a_decided_verdict():
    assert SR.deciding_ok([], ["a line"], [], "a line here", "supported", SR.norm) is False


def test_deciding_ok_needs_every_given_line_inside_the_material():
    assert SR.deciding_ok(["not in there"], ["a line"], [], "the real material", "supported", SR.norm) is False
    # a given line that is in the material and covers the key is accepted
    assert SR.deciding_ok(["a line"], ["a line"], [], "a line is in the material", "supported", SR.norm) is True


def test_critic_mismatch_none_on_both_sides_is_agreement():
    assert SR.critic_mismatch([], [], "material") is False


def test_critic_mismatch_none_on_one_side_only_is_a_mismatch():
    assert SR.critic_mismatch(["a line"], [], "a line") is True
    assert SR.critic_mismatch([], ["a line"], "a line") is True


def test_critic_mismatch_a_shared_line_is_agreement():
    assert SR.critic_mismatch(["a shared line"], ["a shared line"], "a shared line in material") is False


def test_critic_mismatch_disjoint_uncovered_sets_mismatch():
    # no shared line, neither set covers the other -> a mismatch (the final return)
    assert SR.critic_mismatch(["left line"], ["right line"], "left line\nright line") is True


def test_deciding_covers_is_one_way_containment_in_the_material():
    assert SR.deciding_covers(["alpha beta gamma"], ["alpha beta"], "alpha beta gamma") is True
    assert SR.deciding_covers(["alpha beta"], ["alpha beta gamma"], "alpha beta gamma") is False
