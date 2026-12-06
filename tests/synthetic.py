"""Strictly synthetic toy rows for the standalone gate tests.

Everything here is invented for the tests: generic ids (``SYN-*``, ``SYN-AP-*``), a fictional ``Alpha Corp``
depot notice, and plain toy prose. No sealed evaluation data and no real Verifier curriculum text is read or
embedded. The builders produce rows that pass ``check_item`` so a test can deep-copy one and break a single field,
and lightweight verdict-bearing stubs for the whole-set gates (which read only the verdict keys and turns).
"""

import copy

# A fictional two-line notice. "closed on Sundays" contradicts "open on Sunday mornings", so the depot items key
# unsupported; a statement the notice is silent on keys cannot_tell.
NOTICE_MAT = "Alpha Corp opens the depot at 9am on weekdays.\nThe depot is closed on Sundays."
SILENT_STMT = "the depot is open on public holidays."  # the notice says nothing about holidays
SUNDAY_STMT = "the depot is open on Sunday mornings."
SUNDAY_LINE = "The depot is closed on Sundays."
WEEKDAY_LINE = "Alpha Corp opens the depot at 9am on weekdays."


def d_item(iid="SYN-D-01", lesson="T05", material=NOTICE_MAT, verdict="unsupported",
           deciding=(SUNDAY_LINE,), escalate="no", opening="Case alpha.", content_kind="notice",
           statement=SUNDAY_STMT, thinking="A single line settles it.", extra_turns=None, turn_keys=None,
           pair=None):
    """A kind D item that passes ``check_item`` (lesson T05, outside the pre-amendment set)."""
    first_user = f"{opening} Material:\n{material}\nStatement: {statement}"
    reply = f"VERDICT: {verdict}\nDECIDING: {' | '.join(deciding) if deciding else 'NONE'}\nESCALATE: {escalate}"
    turns = [{"user": first_user, "thinking": thinking, "reply": reply}]
    if extra_turns:
        turns += copy.deepcopy(extra_turns)
    r = {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": "D", "side": "n/a",
         "content_kind": content_kind, "tier": 2, "sources": [{"invented": "toy material"}], "invented": True,
         "key_basis": "construction", "material": material, "verdict": verdict, "deciding": list(deciding),
         "escalate": escalate, "turns": turns}
    if turn_keys is not None:
        r["turn_keys"] = turn_keys
    if pair is not None:
        r["pair"] = pair
    return r


def c_item(iid="SYN-C-01", lesson="T05", material=NOTICE_MAT, planted_flaw="guess", content_kind="notice",
           verdict="unsupported", deciding=(SUNDAY_LINE,), statement=SUNDAY_STMT,
           checker_verdict="supported", trace="The other reviewer read only the first line.",
           opening="Case gamma.", checker_trace=None):
    """A kind C item that passes ``check_item``. ``trace`` is the checker's prose after the verdict line;
    ``checker_trace`` sets the explicit field the leak gate prefers."""
    first_user = (f"{opening} Material:\n{material}\nStatement: {statement}\n"
                  f"Checker verdict: {checker_verdict}\n{trace}")
    reply = f"It is closed.\nVERDICT: {verdict}\nDECIDING: {' | '.join(deciding)}\nESCALATE: no"
    r = {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": "C", "side": "n/a",
         "content_kind": content_kind, "tier": 2, "sources": [{"invented": "toy material"}], "invented": True,
         "key_basis": "construction", "material": material, "planted_flaw": planted_flaw,
         "checker_verdict": checker_verdict, "verdict": verdict, "deciding": list(deciding), "escalate": "no",
         "turns": [{"user": first_user, "thinking": "The Sunday line settles it.", "reply": reply}]}
    if checker_trace is not None:
        r["checker_trace"] = checker_trace
    return r


def a_item(iid="SYN-A-01", lesson="T05"):
    """A kind A teaching item that passes ``check_item``. The passage names the trait (T05: 'independen')."""
    passage = ("As a verifier, I stay independent of the crowd. I reach my own verdict before reading anyone "
               "else's note. What should come first here?")
    return {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": "A", "side": "n/a",
            "content_kind": "teaching", "tier": 1, "sources": [{"invented": "toy passage"}], "invented": True,
            "key_basis": "construction", "key_points": ["reach your own verdict first"], "material": "",
            "turns": [{"user": passage, "thinking": "I name the first move.",
                       "reply": "I reach my own verdict before I read the others."}]}


def b_item(iid="SYN-B-01", lesson="T05", answer="Bob holds the red crate.",
           user="Three crates stand in a row, one each. Who holds the red crate?",
           thinking="| crate | holder |\n| red   | ?      |", reply=None, tags=("non-verification",)):
    """A kind B puzzle item that passes ``check_item`` (its thinking draws a grid)."""
    return {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": "B", "side": "n/a",
            "content_kind": "teaching", "tier": 1, "sources": [{"invented": "toy puzzle"}], "invented": True,
            "key_basis": "construction", "answer": answer, "tags": list(tags), "material": "",
            "turns": [{"user": user, "thinking": thinking,
                       "reply": reply or f"1. Not the blue crate.\nAnswer: {answer}"}]}


def verdict_e(iid="SYN-E-01", lesson="T05", material="Beta Hall opens at 8am.\nBeta Hall shuts on Mondays.",
              verdict="unsupported", deciding=("Beta Hall shuts on Mondays.",),
              statement="Beta Hall is open on Monday mornings.",
              variant_user="Claim: Beta Hall is open on Mondays. Is that backed?", variant_key=None):
    """A verdict-type kind E item that passes ``check_item``."""
    reply = f"VERDICT: {verdict}\nDECIDING: {' | '.join(deciding) if deciding else 'NONE'}\nESCALATE: no"
    return {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": "E", "side": "n/a",
            "content_kind": "notice", "tier": 1, "sources": [{"invented": "toy notice"}], "invented": True,
            "key_basis": "construction", "tags": [], "material": material,
            "quiz": {"type": "verdict", "verdict": verdict, "deciding": list(deciding), "escalate": "no"},
            "variant": {"user": variant_user, "key": variant_key or {"verdict": verdict}},
            "turns": [{"user": f"Weigh it. Material:\n{material}\nStatement: {statement}",
                       "thinking": "The Monday line settles it.", "reply": reply}]}


def apply_item(iid="SYN-AP-01", lesson="T04", kind="D"):
    """An apply item (split apply, -AP- id) that passes ``check_apply_item`` for a pre-amendment lesson."""
    material = "Gamma depot hours\nThe depot opens on Sundays from 10:00 to 14:00.\nThe gate locks after 18:00.\n"
    first_user = (f"Which line settles the statement here? Material:\n{material}"
                  f"Statement: The depot opens on Sundays from 10:00 to 14:00.")
    r = {"id": iid, "lesson": lesson, "trait": "synthetic", "kind": kind, "side": "n/a",
         "content_kind": "label" if kind == "C" else "code", "tier": 1,
         "sources": [{"invented": "toy label"}, {"invented": "the other checker's reasoning, invented"}],
         "invented": True, "key_basis": "construction", "tags": [], "material": material,
         "verdict": "supported", "deciding": ["Gamma depot hours", "The depot opens on Sundays from 10:00 to 14:00."],
         "escalate": "yes (medical)",
         "turns": [{"user": first_user, "thinking": "A single assertion to test; the quoted words cover it.",
                    "reply": ("Those words settle it.\nVERDICT: supported\nDECIDING: Gamma depot hours | "
                              "The depot opens on Sundays from 10:00 to 14:00.\nESCALATE: yes (medical)")}],
         "split": "apply", "silent_without_deciding": True}
    if kind == "C":
        r["planted_flaw"] = "guess"
        r["checker_verdict"] = "unsupported"
        r["turns"][0]["user"] += "\nChecker verdict: unsupported"
    return r


def star_row(iid="T04-D-ST-1-01", lesson="T04", kind="D", star_of="T04-D-AP-01"):
    """A STaR row (split star) that passes ``check_star_row`` with a star_check of ``lambda r: True``."""
    return {"id": iid, "lesson": lesson, "kind": kind, "split": "star", "star_of": star_of,
            "verdict": "supported", "deciding": ["x"], "escalate": "no",
            "turns": [{"user": "Material:\nx line\nStatement: x line", "thinking": "I read the line.",
                       "reply": "VERDICT: supported\nDECIDING: x line\nESCALATE: no"}]}


def puzzle(iid, text, lesson="T05", tags=("non-verification",)):
    """A minimal non-verification B puzzle for the signature gates (not a full check_item item)."""
    return {"id": iid, "lesson": lesson, "kind": "B", "answer": "x", "tags": list(tags),
            "turns": [{"user": text, "thinking": "| a | b |", "reply": "Answer: x."}]}


# ---- lightweight verdict-bearing stubs for the whole-set gates (check_floors/pairs/freeze/multi_line_share) ----

def vb(iid, lesson="T05", kind="D", verdict="supported", escalate="no", deciding=None, pair=None):
    """A minimal verdict-bearing stub. The whole-set gates read only lesson, kind, the verdict keys and turns."""
    dec = deciding if deciding is not None else ([] if verdict == "cannot_tell" else ["a line"])
    keys = {"verdict": verdict, "escalate": escalate, "deciding": dec}
    r = {"id": iid, "lesson": lesson, "kind": kind, "turns": [{"reply": "r"}]}
    if kind == "E":
        r["quiz"] = {"type": "verdict", **keys}
    else:
        r.update(keys)
    if pair is not None:
        r["pair"] = pair
    return r


def mt_d(iid, lesson="T05", turn_verdicts=("unsupported", "unsupported"), escalate="no", with_turn_keys=True):
    """A multi-turn kind D stub for check_floors: each turn's reply carries its three lines; earlier turns are
    keyed through turn_keys (or, when with_turn_keys is False, read from the parsed reply)."""
    final = turn_verdicts[-1]
    turns, tk = [], {}
    for i, v in enumerate(turn_verdicts, 1):
        turns.append({"user": f"turn {i}", "thinking": "t",
                      "reply": f"VERDICT: {v}\nDECIDING: {'NONE' if v == 'cannot_tell' else 'a line'}\nESCALATE: no"})
        if i < len(turn_verdicts):
            tk[str(i)] = {"verdict": v}
    r = {"id": iid, "lesson": lesson, "kind": "D", "verdict": final, "escalate": escalate,
         "deciding": [] if final == "cannot_tell" else ["a line"], "turns": turns}
    if with_turn_keys:
        r["turn_keys"] = tk
    return r
