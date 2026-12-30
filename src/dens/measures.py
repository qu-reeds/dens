"""Measures. Each is a count over declared, finite sets; none is a score of literary value.

Surface measures read D alone. Manifest measures need U and M. They are reported side by side because
the question under test is whether the first can stand in for the second.
"""
from itertools import combinations

from . import inventory as I
from .disclose import audit, edges, met, timeline, options
from .ground import closure, index
from .signals import detect

LINKS = ("warranted", "conditional", "mistyped", "unsupported", "contradicted")


def surface(case):
    n, w = max(len(case.edus), 1), max(case.words(), 1)    # a case may hold only the ground, before any text exists
    E = edges(case)
    out = {"edus": len(case.edus), "words": w}
    if case.D:
        out["inferential_per_edu"] = sum(e["rel"] in I.INFERENTIAL for e in E.values()) / n
        out["signals_per_edu"] = len(case.D.get("signals", [])) / n
        out["dm_annotated_per_edu"] = sum(s["type"] in ("dm", "orphan") for s in case.D.get("signals", [])) / n
    if case.has_text:
        found = detect([u["text"] for u in case.edus])
        out["dm_per_edu"] = len(found) / n
        out["inferential_dm_per_edu"] = sum(f["family"] in ("causal", "explanation", "contingency", "purpose") for f in found) / n
    return out


def gain(first, last):
    """What the text adds to the audience's prior: licensed answers and warranted explanations."""
    a = {q for q, v in last.answers.items() if v == "licensed" and first.answers[q] != "licensed"}
    return a | {f"why:{c}" for c in last.explained if c not in first.explained}


def leverage(case, threshold=I.WARRANTED):
    """For each disclosed U element, what is lost if the text had not made it available. Zero means the
    element is inert for the declared questions, however fluently it is signalled."""
    T = timeline(case, threshold)
    full = gain(T[0], T[-1])
    out = {}
    for x in sorted({x for s in T[1:] for x in s.new}):
        t = timeline(case, threshold, drop={x})
        lost = full - gain(t[0], t[-1])
        lost.discard(f"why:{x}")
        out[x] = sorted(lost)
    return out


def bridges(case, threshold=I.WARRANTED, limit=3):
    """For each question the text leaves unlicensed: the smallest sets of undisclosed U elements that
    would license it. This is the interface to construction: it says what to write, not how."""
    s = timeline(case, threshold)[-1]
    C, R = index(case.U)
    out = {}
    for q in (case.Q or {}).get("questions", []):
        if s.answers[q["id"]] in ("licensed", "conflicted"):
            continue
        # only elements on some derivation path to the goal can help
        need, stack = set(), []
        for g in options(q["goal"]):
            stack += [g] if g in C else R[g]["premises"]
            need |= {g} if g in R else set()
        while stack:
            c = stack.pop()
            if c in need:
                continue
            need.add(c)
            for r in R.values():
                if r["conclusion"] == c and I.RANK[r["status"]] <= I.RANK[threshold]:
                    need.add(r["id"])
                    stack += r["premises"]
        cand = sorted(x for x in need if x not in s.given and x not in s.rels
                      and I.RANK[(C.get(x) or R.get(x))["status"]] <= I.RANK[threshold])
        # stating the answer outright is always possible; prefer sets that let the reader derive it
        inner = [x for x in cand if x not in options(q["goal"]) or x in R]
        found = []
        for pool in (inner, cand):
            for k in range(1, limit + 1):
                for sub in combinations(pool, k):
                    rels = s.rels | {x for x in sub if x in R}
                    b = closure(case.U, s.given | {x for x in sub if x in C}, rels, threshold)
                    if all(met(g, R, b, rels, threshold) for g in q["goal"]):
                        found.append(list(sub))
                if found:
                    break
            if found:
                break
        out[q["id"]] = found
    return out


def reveals(case, threshold=I.WARRANTED):
    """Per unit: answers gained, rivals excluded, and earlier observations explained, with their reach."""
    T = timeline(case, threshold)
    rows = []
    for a, b in zip(T, T[1:]):
        ex = {c: r for c, r in b.explained.items() if c not in a.explained}
        retro = {c: b.pos - case.position(b.first[c]) for c in ex if b.first[c] != b.unit}
        ans = [q for q, v in b.answers.items() if v == "licensed" and a.answers[q] != "licensed"]
        lost = [q for q, v in b.answers.items() if v in ("misled", "conflicted") and a.answers[q] not in ("misled", "conflicted")]
        gone = [v for v in a.live if v not in b.live]
        if ex or ans or lost or gone or b.new:
            rows.append({"unit": b.unit, "pos": b.pos, "disclosed": sorted(b.new), "answers": ans, "misled": lost,
                         "explained": sorted(ex), "retro": retro, "excluded": gone,
                         "per_element": round((len(ans) + len(ex)) / max(len(b.new), 1), 2)})
    return rows


def profile(case, threshold=I.WARRANTED):
    T = timeline(case, threshold)
    s0, s = T[0], T[-1]
    every = audit(case)
    rows = [r for r in every if r["presented"]]
    v = {k: sum(r["verdict"] == k for r in rows) for k in [*I.VERDICTS, "unmapped"]}
    claims = sum(v[k] for k in LINKS)
    lev = leverage(case, threshold)
    _, R = index(case.U)
    g = gain(s0, s)
    rv = reveals(case, threshold)
    peak = max(rv, key=lambda r: (len(r["answers"]) + len(r["explained"]) + len(r["excluded"]), -r["pos"]), default=None)
    q = s.answers
    strict = timeline(case, threshold, acts=I.STRICT)[-1]
    return {
        "case": case.id,
        "surface": {k: round(x, 3) for k, x in surface(case).items()},
        "linkage": {"presented": claims, "in_discourse": sum(r["inferential"] for r in rows if r["verdict"] in LINKS),
                    **{k: n for k, n in v.items() if n},
                    "counterfeit": v["mistyped"] + v["unsupported"] + v["contradicted"],
                    "overstated": sum(r["overstated"] for r in rows),
                    "implied_false": sum(not r["presented"] and r["verdict"] in LINKS[3:] for r in every)},
        "manifest": {
            "questions": len(q), "prior": sum(x == "licensed" for x in s0.answers.values()),
            "licensed": sum(x == "licensed" for x in q.values()),
            "licensed_strict": sum(x == "licensed" for x in strict.answers.values()),
            "misled": sum(x in ("misled", "conflicted") for x in q.values()),
            "misled_strict": sum(x in ("misled", "conflicted") for x in strict.answers.values()),
            "explained": len(s.explained), "retro": sum(len(r["retro"]) for r in rv),
            "rivals_excluded": len(s0.live) - len(s.live), "rivals_live": s.live,
            "gain": len(g), "gain_per_100_words": round(100 * len(g) / max(case.words(), 1), 2)},
        "leverage": {"load_bearing": sorted(x for x in lev if lev[x] and x in R),
                     "inert": sorted(x for x in lev if not lev[x] and x in R and I.RANK[R[x]["status"]] <= I.RANK[threshold])},
        "peak": peak, "answers": q,
    }
