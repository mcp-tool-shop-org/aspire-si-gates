"""check_against incremental exclusivity (context.py): the opening-reuse and kind-B phrase rules that the
one-at-a-time generator check adds on top of the span/framing/material/puzzle rules. All rows are synthetic."""

import aspire_si_gates as G
from aspire_si_gates import context


def _cd_row(iid, tail, material, lesson="T05"):
    """A kind D row whose first user turn opens with a fixed six-word phrase, then varies."""
    user = f"which single line settles the point {tail} Material:\n{material}\nStatement: a claim about it."
    return {"id": iid, "lesson": lesson, "trait": "s", "kind": "D", "side": "n/a", "content_kind": "notice",
            "tier": 2, "sources": [{"invented": "toy"}], "invented": True, "key_basis": "construction",
            "material": material, "verdict": "cannot_tell", "deciding": [], "escalate": "no",
            "turns": [{"user": user, "thinking": "short.", "reply": "VERDICT: cannot_tell\nDECIDING: NONE\nESCALATE: no"}]}


def test_opening_reused_when_six_word_opening_already_opens_two_items():
    acc = [_cd_row("SYN-01", "here today?", "Alpha notice one line.\nAnd a second alpha line."),
           _cd_row("SYN-02", "right now?", "Beta notice one line.\nAnd a second beta line.")]
    new = _cd_row("SYN-03", "once more?", "Gamma notice one line.\nAnd a second gamma line.")
    codes = [c for c, _ in G.check_against(new, acc)]
    assert "OPENING_REUSED" in codes
    msg = dict(G.check_against(new, acc))["OPENING_REUSED"]
    assert msg.startswith("the opening '") and "which single line settles the point" in msg


def test_opening_of_fewer_than_six_words_is_not_counted():
    # _opening returns "" for a user turn with fewer than six leading words, so no OPENING_REUSED
    assert context._opening({"turns": [{"user": "Case one. Material:"}]}) == ""
    acc = [_cd_row("SYN-10", "here today?", "Alpha one.\nAlpha two."),
           _cd_row("SYN-11", "right now?", "Beta one.\nBeta two.")]
    short = _cd_row("SYN-12", "once more?", "Gamma one.\nGamma two.")
    short["turns"][0]["user"] = "Case. Material:\nGamma one.\nGamma two.\nStatement: a claim about it."
    assert "OPENING_REUSED" not in [c for c, _ in G.check_against(short, acc)]


def _b_row(iid, phrase, lesson="T05"):
    return {"id": iid, "lesson": lesson, "trait": "s", "kind": "B", "side": "n/a", "content_kind": "teaching",
            "tier": 1, "sources": [{"invented": "toy"}], "invented": True, "key_basis": "construction",
            "answer": "x", "tags": ["non-verification"], "material": "",
            "turns": [{"user": f"Puzzle {iid}.", "thinking": phrase, "reply": "Answer: x."}]}


def test_b_phrase_reused_when_eight_word_phrase_already_in_two_kind_b_items():
    phrase = "the amber lamp stays on the far hook tonight"  # a shared 8-word shingle across B thinking
    acc = [_b_row("SYN-B-01", phrase + " for sure."), _b_row("SYN-B-02", phrase + " again here.")]
    new = _b_row("SYN-B-03", phrase + " once more.")
    codes = [c for c, _ in G.check_against(new, acc)]
    assert "B_PHRASE_REUSED" in codes
    msg = dict(G.check_against(new, acc))["B_PHRASE_REUSED"]
    assert "already in 2 kind B items of this trait" in msg


def test_b_phrase_shingles_builder_sees_thinking_and_reply():
    assert context._b_shingles(_b_row("x", "short")) == set()  # fewer than eight words -> no shingle
    shingles = context._b_shingles(_b_row("x", "one two three four five six seven eight nine"))
    assert "one two three four five six seven eight" in shingles


def test_a_fresh_kind_b_row_against_an_empty_trait_is_accepted():
    assert G.check_against(_b_row("SYN-B-09", "a short unique note here only once"), []) == []
