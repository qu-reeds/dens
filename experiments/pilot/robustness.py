"""Does each result survive a change of annotator? Every case under every pairing of discourse graph and map, strict and
charitable, plus the stress tests and what each revision of post 9 changed.

    DENS_CORPUS=... python experiments/pilot/robustness.py CASE_DIR... > experiments/pilot/results.json
"""
import sys
from pathlib import Path

from dens import inventory as I, stress
from dens.disclose import timeline, validate
from dens.measures import profile
from dens.model import Case, dumps, read


def carry(M, old, new):
    """A map names edges of the graph it was made on. Find the same edge in another graph by what it joins and its
    class; where there is none, keep the disclosure at the last unit the edge covered, so only the audit loses it."""
    key = lambda e: (tuple(map(tuple, e.get("parts") or [e.get("nucleus", e.get("source")), e.get("satellite", e.get("target"))])), e["rel"].split("-")[0])
    at = {key(e): e["id"] for e in [*new["relations"], *new.get("secondary", [])]}
    was = {e["id"]: e for e in [*old["relations"], *old.get("secondary", [])]}
    out = []
    for m in M["map"]:
        if "edge" in m:
            e = was[m["edge"]]
            m = {**m, "edge": at[key(e)]} if key(e) in at else {
                **{k: v for k, v in m.items() if k not in ("edge", "verdict")}, "at": [f"e{max(b for _, b in key(e)[0])}"]}
            if "at" in m and not m["u"]:
                continue
        out.append(m)
    return {**M, "map": out}


def variants(path):
    for d in ("D", "D.b"):              # D.a differs from D only where adjudication changed a label
        for m in ("M", "M.a", "M.b"):
            if (path / f"{d}.json").exists() and (path / f"{m}.json").exists():
                c = Case(path)
                D = c.D
                c.D, c.M = read(path / f"{d}.json"), read(path / f"{m}.json")
                if d == "D.b":
                    c.M = carry(c.M, D, c.D)
                yield d, m, c


out = {}
for path in map(Path, sys.argv[1:]):
    rows = {}
    for d, m, c in variants(path):
        assert not validate(c), (c.id, d, m, validate(c))
        p = profile(c)
        rows[f"{d} {m}"] = {k: p["linkage"].get(k, 0) for k in ("presented", "in_discourse", "counterfeit", "overstated", "implied_false")} | {
            k: p["manifest"][k] for k in ("licensed", "licensed_strict", "misled", "explained", "retro")} | {
            "inferential_per_edu": p["surface"].get("inferential_per_edu")}
    c = Case(path)
    s = stress.run(c)
    out[c.id] = {"variants": rows, "answers": {k: v for k, v in profile(c)["answers"].items()},
                 "strict_answers": timeline(c, acts=I.STRICT)[-1].answers,
                 "stress": {k: {x: v[x] for x in ("inferential_per_edu", "licensed", "gain", "counterfeit") if x in v} | (
                     {"relation": v["relation"]} if "relation" in v else {}) for k, v in s.items() if k != "shuffle"} | {"shuffle": s["shuffle"]}}
order = ["mibz2-v050", "mibz2-v051b", "mibz2-v053", "mibz2-v054", "mibz2-v056", "mibz2-v058", "mibz2-v060", "mibz2-v062", "mibz2-posted-with-film"]
if all(o in out for o in order):
    steps = []
    for a, b in zip(order, order[1:]):
        A, B = out[a]["answers"], out[b]["answers"]
        steps.append({"from": a, "to": b, "gained": [q for q in B if B[q] == "licensed" != A[q]], "lost": [q for q in B if A[q] == "licensed" != B[q]],
                      "misled": [q for q in B if B[q] in ("misled", "conflicted")]})
    out["revision"] = steps
print(dumps(out))
