"""check_against: the refusals a new row earns from rows already accepted, one at a time.

The exclusivity checks of check_batch, made incremental, each with a stable reason code and a short message that a
generator hands back to its writer verbatim. Share-based checks (phrase frequency, formulas, floors, pairs) need the
finished set and stay in check_batch.
"""

from collections import Counter, defaultdict

from . import gates as G
from .constants import PRE_AMENDMENT_LESSONS

# Code -> message template. The codes never change; a message changes only on purpose (a test pins this table).
REASONS = {
    "DUPLICATE_ID": "the id {x} is already used",
    "SPAN_REUSED": "the wording '{x}' is already in 2 items of this trait; reword it",
    "FRAMING_REUSED": "the framing '{x}' is already used; write a new one",
    "MATERIAL_REUSED": "this material is already used; take another excerpt",
    "PUZZLE_SHAPE_REUSED": "this trait already has a puzzle shaped {x}; use another structure",
    "PUZZLE_SHAPE_BATCH": "two puzzles in this batch are already shaped {x}; use another structure",
    "OPENING_REUSED": "the opening '{x}' already opens 2 items of this trait; vary it",
    "B_PHRASE_REUSED": "the phrase '{x}' is already in 2 kind B items of this trait; reword it",
    "TRACE_REUSED": "the wording '{x}' comes from a stored model trace; item text is never drawn from traces",
}


def _reason(code: str, x="") -> tuple:
    return code, REASONS[code].format(x=x)


def _opening(r: dict) -> str:
    turns = G._turns_of(r)
    user = G._as_str(turns[0].get("user")) if turns else ""
    words = G.re.findall(r"[a-z']+", user.lower())[:6]
    return " ".join(words) if len(words) == 6 else ""


def _b_shingles(r: dict) -> set:
    return G._shingles(" ".join(G._as_str(t.get("thinking")) + " " + G._as_str(t.get("reply")) for t in G._turns_of(r)))


def check_against(r: dict, accepted: list[dict], pre_amendment=PRE_AMENDMENT_LESSONS,
                  models: dict | None = None) -> list[tuple]:
    """[(code, message)] for every exclusivity rule the row breaks against the accepted rows, one example per code,
    in a fixed order; [] when it may be accepted. Run check_item on the row as well. `models` is the {id: model}
    map of sidecar models (the new row's and the accepted rows'): puzzles are signed by gates.puzzle_sig, as the
    batch gate signs them."""
    if not isinstance(r, dict):
        raise G.DataError(f"row must be a dict, got {type(r).__name__}")

    # Validate candidate row up front (matching AcceptedIndex.check semantics).
    where = str(r.get("id", "?"))
    rid = G._require_hashable(r.get("id"), where, "id")
    lesson = G._require_hashable(r.get("lesson"), where, "lesson")
    pair = r.get("pair")
    if pair is not None:
        G._require_hashable(pair, where, "pair")

    # Fast single-pass scan over accepted rows: only compute expensive per-lesson
    # spans, materials, openings, and B-shingles for rows matching `lesson` (and
    # skip cross-lesson framing/puzzle checks when `lesson in pre_amendment` or
    # when the candidate row does not need them). Preserves exact validation and
    # reason ordering of AcceptedIndex(accepted, pre_amendment, models).check(r).
    check_non_skip = lesson not in pre_amendment
    cand_spans = G._spans(r) if check_non_skip else set()
    cand_framing = G.framing_of(r) if check_non_skip else ""
    cand_material = G.ws(G._as_str(r.get("material"))).lower() if check_non_skip else ""
    cand_is_puzzle = G._is_puzzle(r) if check_non_skip else False
    cand_sig = G.puzzle_sig(r, models) if cand_is_puzzle else None
    cand_kind = r.get("kind")
    cand_opening = _opening(r) if (check_non_skip and cand_kind in ("C", "D", "E")) else ""
    cand_b_shingles = _b_shingles(r) if (check_non_skip and cand_kind == "B") else set()

    dup_id = False
    span_counts: Counter = Counter()
    framing_hit = False
    material_users: list = []
    puzzle_same_lesson = False
    puzzle_batch_count = 0
    opening_count = 0
    b_counts: Counter = Counter()

    for row in accepted:
        if not isinstance(row, dict):
            continue
        row_where = str(row.get("id", "?"))
        row_id = G._require_hashable(row.get("id"), row_where, "id")
        row_lesson = G._require_hashable(row.get("lesson"), row_where, "lesson")
        row_pair = row.get("pair")
        if row_pair is not None:
            G._require_hashable(row_pair, row_where, "pair")
        if row_id == rid:
            dup_id = True
        if not check_non_skip or row_lesson in pre_amendment:
            continue
        if cand_framing and not framing_hit and G.framing_of(row) == cand_framing:
            framing_hit = True
        if cand_is_puzzle and G._is_puzzle(row):
            row_sig = G.puzzle_sig(row, models)
            if row_sig == cand_sig:
                puzzle_batch_count += 1
                if row_lesson == lesson:
                    puzzle_same_lesson = True
        if row_lesson != lesson:
            continue
        if cand_spans:
            for sp in G._spans(row):
                if sp in cand_spans:
                    span_counts[sp] += 1
        if cand_material:
            row_mat = G.ws(G._as_str(row.get("material"))).lower()
            if row_mat == cand_material:
                material_users.append(row_pair)
        if cand_opening and row.get("kind") in ("C", "D", "E"):
            if _opening(row) == cand_opening:
                opening_count += 1
        if cand_b_shingles and row.get("kind") == "B":
            for sh in _b_shingles(row):
                if sh in cand_b_shingles:
                    b_counts[sh] += 1

    out = []
    if dup_id:
        out.append(_reason("DUPLICATE_ID", rid))
    if not check_non_skip:
        return out
    span_hits = sorted(sp for sp, c in span_counts.items() if c >= 2)
    if span_hits:
        out.append(_reason("SPAN_REUSED", span_hits[0]))
    if framing_hit:
        out.append(_reason("FRAMING_REUSED", cand_framing))
    if cand_material:
        if len(material_users) >= 2 or (material_users and (pair is None or material_users[0] != pair)):
            out.append(_reason("MATERIAL_REUSED"))
    if cand_is_puzzle:
        if puzzle_same_lesson:
            out.append(_reason("PUZZLE_SHAPE_REUSED", G.describe_signature(cand_sig)))
        elif puzzle_batch_count >= 2:
            out.append(_reason("PUZZLE_SHAPE_BATCH", G.describe_signature(cand_sig)))
    if cand_opening and opening_count >= 2:
        out.append(_reason("OPENING_REUSED", cand_opening))
    if cand_b_shingles:
        b_hits = sorted(sh for sh, c in b_counts.items() if c >= 2)
        if b_hits:
            out.append(_reason("B_PHRASE_REUSED", b_hits[0]))
    return out


class AcceptedIndex:
    """Append-only snapshot for generators. Rebuild after editing a row or sidecar in place."""

    def __init__(self, rows=(), pre_amendment=PRE_AMENDMENT_LESSONS, models=None, traces=()):
        self.skip = pre_amendment
        self.models = models
        self.ids = set()
        self.spans = defaultdict(Counter)
        self.learned = set()
        self.trace_spans = set()
        self.framings = set()
        self.materials = defaultdict(list)
        self.puzzles = set()
        self.shapes = Counter()
        self.openings = Counter()
        self.phrases = defaultdict(Counter)
        for trace in traces:
            self.add_trace(trace)
        for row in rows:
            if isinstance(row, dict):
                self.add(row)

    def add_trace(self, trace):
        for line in G._as_str(trace).splitlines():
            self.trace_spans.update(G.line_spans(line))

    def add(self, row):
        if not isinstance(row, dict):
            raise G.DataError(f"row must be a dict, got {type(row).__name__}")
        where = str(row.get("id", "?"))
        rid = G._require_hashable(row.get("id"), where, "id")
        lesson = G._require_hashable(row.get("lesson"), where, "lesson")
        pair = row.get("pair")
        if pair is not None:
            G._require_hashable(pair, where, "pair")
        self.ids.add(rid)
        spans = G._spans(row)
        self.learned.update(spans)
        if lesson in self.skip:
            return
        self.spans[lesson].update(spans)
        self.framings.add(G.framing_of(row))
        material = G.ws(G._as_str(row.get("material"))).lower()
        if material:
            self.materials[lesson, material].append(pair)
        if G._is_puzzle(row):
            sig = G.puzzle_sig(row, self.models)
            self.puzzles.add((lesson, sig))
            self.shapes[sig] += 1
        if row.get("kind") in ("C", "D", "E"):
            self.openings[lesson, _opening(row)] += 1
        if row.get("kind") == "B":
            self.phrases[lesson].update(_b_shingles(row))

    def check_traces(self, r):
        if not isinstance(r, dict):
            raise G.DataError(f"row must be a dict, got {type(r).__name__}")
        mine = G._spans(r)
        hit = (mine & self.trace_spans) - self.learned
        for line in G._content_lines(r).splitlines():
            hit.difference_update(G.line_spans(line))
        return [_reason("TRACE_REUSED", min(hit))] if hit else []

    def check(self, r):
        if not isinstance(r, dict):
            raise G.DataError(f"row must be a dict, got {type(r).__name__}")
        where = str(r.get("id", "?"))
        rid = G._require_hashable(r.get("id"), where, "id")
        lesson = G._require_hashable(r.get("lesson"), where, "lesson")
        pair = r.get("pair")
        if pair is not None:
            G._require_hashable(pair, where, "pair")
        out = []
        if rid in self.ids:
            out.append(_reason("DUPLICATE_ID", rid))
        if lesson in self.skip:
            return out
        counts = self.spans.get(lesson, {})
        hit = sorted(sp for sp in G._spans(r) if counts.get(sp, 0) >= 2)
        if hit:
            out.append(_reason("SPAN_REUSED", hit[0]))
        # framing: unique across every accepted row
        f = G.framing_of(r)
        if f and f in self.framings:
            out.append(_reason("FRAMING_REUSED", f))
        # material: once, or twice as a contrast pair
        m = G.ws(G._as_str(r.get("material"))).lower()
        if m:
            users = self.materials.get((lesson, m), [])
            if len(users) >= 2 or (users and (pair is None or users[0] != pair)):
                out.append(_reason("MATERIAL_REUSED"))
        # puzzle structure: once per lesson, twice per batch
        if G._is_puzzle(r):
            sig = G.puzzle_sig(r, self.models)
            if (lesson, sig) in self.puzzles:
                out.append(_reason("PUZZLE_SHAPE_REUSED", G.describe_signature(sig)))
            elif self.shapes[sig] >= 2:
                out.append(_reason("PUZZLE_SHAPE_BATCH", G.describe_signature(sig)))
        # the 6-word opening of a C, D or E user turn: at most 2 items of a lesson
        if r.get("kind") in ("C", "D", "E"):
            op = _opening(r)
            if op and self.openings[lesson, op] >= 2:
                out.append(_reason("OPENING_REUSED", op))
        # kind B 8-word phrases: at most 2 B items of a lesson
        if r.get("kind") == "B":
            bc = self.phrases.get(lesson, {})
            hit = sorted(sh for sh in _b_shingles(r) if bc.get(sh, 0) >= 2)
            if hit:
                out.append(_reason("B_PHRASE_REUSED", hit[0]))
        return out



def check_not_from_traces(r: dict, traces, accepted=()) -> list[tuple]:
    """[("TRACE_REUSED", message)] when an 8-word span that originated with a model appears in the row; [] otherwise.
    Traces (the student's or a judge's output, from the role store) are observations, never item text.

    One machinery with the diversity gate (R&D, 2026-10-15): the row's spans are gates._spans (material lines, the
    Statement line and the three-line block left out, digits kept, a bracketed quote as one token), and each trace
    line is tokenized by the same gates.line_spans. A trace span counts only when no accepted row holds it: a trained
    student reproduces the dataset's own wording, and reuse of that is SPAN_REUSED's job, not this gate's. Spans of
    the row's own material lines don't count either (a trace quotes the material it was given). Every lesson is
    checked."""
    if not isinstance(r, dict):
        raise G.DataError(f"row must be a dict, got {type(r).__name__}")
    mine = G._spans(r)
    if not mine:
        return []
    accepted_rows = [a for a in accepted if isinstance(a, dict)]
    learned = set().union(*(G._spans(a) for a in accepted_rows)) if accepted_rows else set()
    own = set().union(*(G.line_spans(x) for x in G._content_lines(r).splitlines() or [""]))
    hit = set()
    for t in traces:
        for line in G._as_str(t).splitlines():
            hit |= G.line_spans(line) & mine
    hit -= learned | own
    return [_reason("TRACE_REUSED", min(hit))] if hit else []
