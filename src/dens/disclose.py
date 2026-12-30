"""M and K(t): what each point in the text makes available, and what follows from it there.

K(t) models the evidence and the inferences on offer to a declared audience. It does not claim that
a reader draws them.
"""
from dataclasses import dataclass, field

from . import inventory as I
from .erst import extent
from .ground import closure, index


def anchor(case, m, order=None):
    """The unit at which a correspondence takes effect: the last unit it needs, in the order given."""
    if m["act"] == "omits":
        return None
    if "edge" in m:
        e = edges(case)[m["edge"]]
        a, b = extent(e) if "parts" in e or "nucleus" in e else (
            min(e["source"][0], e["target"][0]), max(e["source"][1], e["target"][1]))
        units = [u["id"] for u in case.edus[a - 1:b]] if order else [case.edus[b - 1]["id"]]
    else:
        units = m["at"]
    return max(units, key=order.index if order else case.index.__getitem__)


def edges(case):
    D = case.D or {}
    return {e["id"]: e for e in [*D.get("relations", []), *D.get("secondary", [])]}


def validate(case):
    bad = []
    C, R = index(case.U)
    known = set(C) | set(R)
    E = edges(case)
    for m in case.M["map"]:
        mid = m.get("id", "?")
        if m["act"] not in I.ACTS:
            bad.append(f"{mid}: unknown act {m['act']}")
        if m["act"] != "omits" and ("edge" in m) == ("at" in m):
            bad.append(f"{mid}: give either 'at' (units) or 'edge' (a D relation)")
        bad += [f"{mid}: unit {u} does not exist" for u in m.get("at", []) if u not in case.index]
        if "edge" in m and m["edge"] not in E:
            bad.append(f"{mid}: D has no edge {m['edge']}")
        bad += [f"{mid}: U has no {x}" for x in m.get("u", []) if x not in known]
        if not m.get("u") and m.get("verdict") not in ("organisational", "unsupported", "indeterminate"):
            bad.append(f"{mid}: maps to nothing in U, so it needs a verdict saying why")
        if m.get("u") and "verdict" in m:
            bad.append(f"{mid}: the verdict is computed from U; do not record one")
    aud = case.audience
    bad += [f"audience: U has no {x}" for x in [*aud.get("claims", []), *aud.get("relations", [])] if x not in known]
    for q in (case.Q or {}).get("questions", []):
        bad += [f"{q['id']}: U has no {x}" for x in [*options(q["goal"]), *q.get("wrong", [])] if x not in known]
        if not all(I.RANK[{**C, **R}[x]["status"]] >= I.RANK["unsupported"] for x in q.get("wrong", []) if x in known):
            bad.append(f"{q['id']}: a 'wrong' element must be unsupported or contradicted in U")
    return bad


@dataclass
class State:
    unit: str
    pos: float
    given: set = field(default_factory=set)       # claims disclosed so far (and the audience's own)
    rels: set = field(default_factory=set)        # relations disclosed so far
    first: dict = field(default_factory=dict)     # claim -> unit of first disclosure
    new: set = field(default_factory=set)         # elements disclosed exactly here
    warranted: dict = field(default_factory=dict)
    apparent: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict)
    explained: dict = field(default_factory=dict)
    live: list = field(default_factory=list)


def options(goals):
    """Every element named by a goal list, alternatives included."""
    return [x for g in goals for x in (g if isinstance(g, list) else [g])]


def met(goal, R, warranted, rels, threshold):
    """A claim is reached when it is derived or given. A relation (a "why") is reached when the reader has
    the relation itself and everything it starts from. A list of goals is met by any one of them."""
    if isinstance(goal, list):
        return any(met(g, R, warranted, rels, threshold) for g in goal)
    if goal not in R:
        return goal in warranted
    r = R[goal]
    return goal in rels and I.RANK[r["status"]] <= I.RANK[threshold] and all(p in warranted for p in r["premises"])


def _evaluate(case, s, threshold):
    U, (C, R) = case.U, index(case.U)
    s.warranted = closure(U, s.given, s.rels, threshold)
    s.apparent = closure(U, s.given, s.rels, None)
    for q in (case.Q or {}).get("questions", []):
        ok = all(met(g, R, s.warranted, s.rels, threshold) for g in q["goal"])
        led = any(w in s.apparent or w in s.rels for w in q.get("wrong", []))
        s.answers[q["id"]] = "conflicted" if ok and led else "licensed" if ok else "misled" if led else "open"
    lim = I.RANK[threshold]
    seen = set(s.first)
    for r in s.rels:
        r = R[r]
        if (r["type"] in I.EXPLANATORY and r["conclusion"] in seen and I.RANK[r["status"]] <= lim
                and all(p in s.warranted for p in r["premises"])):
            s.explained.setdefault(r["conclusion"], r["id"])
    s.live = [v["id"] for v in U.get("rivals", [])
              if not any(all(x in s.warranted for x in g) for g in v.get("excluded_by", []))]
    return s


def timeline(case, threshold=I.WARRANTED, drop=(), order=None, acts=None):
    """States after the audience's prior knowledge and after each unit. `drop` hides U elements from the
    text (not from the audience); `order` presents the units in another order; `acts` limits what counts
    as disclosure, so I.STRICT gives the reading that credits nothing merely implied."""
    C, _ = index(case.U)
    at = {}
    for m in case.M["map"]:
        if m["act"] in (acts or case.acts or I.DISCLOSING):
            at.setdefault(anchor(case, m, order), []).extend(x for x in m.get("u", []) if x not in drop)
    given = set(case.audience.get("claims", []))
    rels = set(case.audience.get("relations", []))
    first = {}
    out = [_evaluate(case, State("prior", -1, set(given), set(rels), {}), threshold)]
    for i, uid in enumerate(order or [u["id"] for u in case.units]):
        new = {x for x in at.get(uid, []) if x not in given and x not in rels}
        for x in at.get(uid, []):
            if x in C:
                given.add(x)
                first.setdefault(x, uid)
            else:
                rels.add(x)
        pos = case.position(uid) if order is None else i
        out.append(_evaluate(case, State(uid, pos, set(given), set(rels), dict(first), new), threshold))
    return out


def verdict(case, m):
    """What the correspondence of a D relation amounts to, computed rather than judged."""
    if not m.get("u"):
        return m["verdict"]
    _, R = index(case.U)
    rs = [R[x] for x in m["u"] if x in R]
    if not rs:
        return "organisational"
    lab = edges(case)[m["edge"]]["rel"] if "edge" in m else None
    shown = I.PRESENTS.get(lab)
    if m.get("presents"):
        shown = set(m["presents"])
    out = []
    for r in rs:
        k = I.RANK[r["status"]]
        if k == I.RANK["contradicted"]:
            out.append("contradicted")
        elif k == I.RANK["unsupported"]:
            out.append("unsupported")
        elif shown and r["type"] not in shown:
            out.append("mistyped")
        else:
            out.append("warranted" if k <= I.RANK["supported"] else "conditional")
    return max(out, key=I.VERDICTS.index)


def audit(case):
    """Every D relation that presents a dependency, with its verdict. Unmapped ones are reported."""
    by, (_, R) = {}, index(case.U)
    for m in case.M["map"]:
        if "edge" in m:
            by.setdefault(m["edge"], []).append(m)
    rows = []
    for eid, e in edges(case).items():
        if e["rel"] not in I.PRESENTS and eid not in by:
            continue
        ms = by.get(eid)
        v = max((verdict(case, m) for m in ms), key=I.VERDICTS.index) if ms else "unmapped"
        soft = [R[x]["status"] for m in ms or [] if m.get("hedged") is False for x in m.get("u", [])
                if x in R and I.RANK["supported"] < I.RANK[R[x]["status"]] < I.RANK["unsupported"]]
        rows.append({"edge": eid, "rel": e["rel"], "verdict": v, "overstated": bool(soft),
                     "u": sorted({x for m in ms or [] for x in m.get("u", [])}),
                     "inferential": e["rel"] in I.INFERENTIAL,
                     "note": "; ".join(m["note"] for m in ms or [] if m.get("note"))})
    return rows
