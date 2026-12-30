"""U: a directed hypergraph of claims and typed relations, and what follows from part of it.

Inference runs from premises to conclusion only. A causal arrow therefore licenses prediction, never
diagnosis: reasoning from an effect back to its cause needs its own `evidences` relation, whose
premises include whatever rules the alternatives out. Nothing is closed over transitively except by
chaining relations the reader has actually been given.
"""
from . import inventory as I


def validate(U):
    bad = []
    claims = {c["id"]: c for c in U["claims"]}
    ev = {e["id"] for e in U.get("evidence", [])}
    ids = [x["id"] for k in ("claims", "relations", "rivals", "evidence") for x in U.get(k, [])]
    bad += [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for c in U["claims"]:
        if c["status"] not in I.STATUS:
            bad.append(f"{c['id']}: unknown status {c['status']}")
        if not c.get("gloss"):
            bad.append(f"{c['id']}: no gloss")
    for r in U["relations"]:
        if r["type"] not in I.U_TYPES:
            bad.append(f"{r['id']}: unknown U type {r['type']}")
        if r["status"] not in I.STATUS:
            bad.append(f"{r['id']}: unknown status {r['status']}")
        for x in [*r["premises"], r["conclusion"]]:
            if x not in claims:
                bad.append(f"{r['id']}: {x} is not a claim")
        if not r["premises"]:
            bad.append(f"{r['id']}: no premises")
        if r["status"] == "conditional" and not r.get("conditions"):
            bad.append(f"{r['id']}: conditional, but no conditions stated")
    for x in [*U["claims"], *U["relations"]]:
        if x["status"] in I.NEEDS_EVIDENCE and not x.get("evidence"):
            bad.append(f"{x['id']}: recorded as {x['status']} without evidence")
        for e in x.get("evidence", []):
            if e not in ev:
                bad.append(f"{x['id']}: evidence {e} does not exist")
    for v in U.get("rivals", []):
        for group in v.get("excluded_by", []):
            for x in group:
                if x not in claims:
                    bad.append(f"rival {v['id']}: {x} is not a claim")
    return bad


def index(U):
    return {c["id"]: c for c in U["claims"]}, {r["id"]: r for r in U["relations"]}


def closure(U, given, relations, threshold=I.WARRANTED):
    """Best derivation of every reachable claim: {claim: (rank, how)}; `how` is None when given, else
    the relation id. A derivation is ranked by its weakest link. threshold=None trusts everything,
    which is what a reader without outside knowledge does."""
    limit = I.RANK[threshold] if threshold else len(I.STATUS)
    C, R = index(U)
    best = {c: (I.RANK[C[c]["status"]], None) for c in given if I.RANK[C[c]["status"]] <= limit}
    todo = [R[r] for r in relations if I.RANK[R[r]["status"]] <= limit]
    changed = True
    while changed:
        changed = False
        for r in todo:
            if all(p in best for p in r["premises"]):
                k = max(I.RANK[r["status"]], *(best[p][0] for p in r["premises"]))
                c = r["conclusion"]
                if c not in best or k < best[c][0]:
                    best[c] = (k, r["id"])
                    changed = True
    return best


def proof(U, best, claim, seen=()):
    """The chain behind a claim, as nested lists: [claim, status, relation, [premises...]]."""
    if claim in seen:
        return [claim, "…"]
    _, R = index(U)
    k, how = best[claim]
    if how is None:
        return [claim, I.STATUS[k], "given", []]
    return [claim, I.STATUS[k], how, [proof(U, best, p, (*seen, claim)) for p in R[how]["premises"]]]


def show(U, tree, ind=0):
    C, R = index(U)
    if len(tree) == 2:
        return "  " * ind + f"{tree[0]} (circular)"
    c, st, how, prem = tree
    head = "  " * ind + f"{c} [{st}] {C[c]['gloss']}"
    if how != "given":
        head += f"\n{'  ' * ind}  ⇐ {how} ({R[how]['type']}, {R[how]['status']})"
    return "\n".join([head, *(show(U, p, ind + 2) for p in prem)])
