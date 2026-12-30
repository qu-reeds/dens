"""Make the blinded grading packets, or score the grades that come back.

    python experiments/readers/grade.py packet OUT_DIR
    python experiments/readers/grade.py score [OUT_DIR] > experiments/readers/results.json

OUT_DIR is the one build.py wrote, with the readers' and graders' JSON added. The answers and grades of the
first run are in experiments/readers/answers, which is what `score` reads by default.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from dens import packets
from dens.agree import kappa
from dens.disclose import timeline
from dens.model import Case, dumps, read

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "experiments/readers"
do, out = sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "answers"
w, p = Case(ROOT / "cases/wend-catch"), Case(ROOT / "cases/mibz2-post9/v062")
LURE = {"q_pickup": "naming by pickup month would stop the overwriting", "q_march": "March's file holds a January trip",
        "q_declared": "wend would notice", "p_return": "the walk returns to the row it started from",
        "p_origin": "the term was made up for this library", "p_hop": "packing into one integer is what lets a hop write a whole word",
        "p_layout": "no: without the packing a hop would not write a whole word"}
QS = [*w.Q["questions"], *({**q, "id": f"p_{q['id'][2:]}"} for q in p.Q["questions"])]
QS = [{**q, "lure": LURE.get(q["id"])} for q in QS]
answers = {f.stem: {a["id"]: a["answer"] for a in read(f)["answers"]} for f in sorted(out.glob("reader*.json"))}

if do == "packet":
    for seed in (1, 2):
        text, key = packets.grading(QS, answers, seed)
        (out / f"grade{seed}.md").write_text(text, encoding="utf8")
        (out / f"grade{seed}.key.json").write_text(json.dumps(key))
    raise SystemExit

G = []
for seed in (1, 2):
    key = read(out / f"grade{seed}.key.json")
    G.append({tuple(key[g["id"]]): g for g in read(out / f"grade{seed}.json")["grades"]})
cond, pred = read(HERE / "conditions.json" if out == HERE / "answers" else out / "key.json"), read(HERE / "predictions.json")
both = sorted(set(G[0]) & set(G[1]))
score = {k: (G[0][k]["score"] + G[1][k]["score"]) / 2 for k in both}
lure = {k: G[0][k]["lure"] and G[1][k]["lure"] for k in both}
rows = []
for r, q in both:
    part = "wend" if q[0] == "q" else "post9"
    c = cond[r][part]
    rows.append({"reader": r, "part": part, "condition": c, "q": q, "score": score[r, q], "lure": lure[r, q],
                 "predicted": pred[part]["q_" + q[2:]][c]})
mean = lambda xs: round(sum(xs) / len(xs), 2) if xs else None


def by(f, rows=rows, what="score"):
    d = defaultdict(list)
    for x in rows:
        d[f(x)].append(x[what])
    return {str(k): {"n": len(v), "mean": mean(v)} for k, v in sorted(d.items())}


def permute(rows, n=10000):
    """Does prediction order go with score, within question? Shuffle conditions over readers, whole readers at a time."""
    rank = {"misled": 0, "open": 0, "implied": 1, "stated": 2}
    readers = sorted({x["reader"] for x in rows})
    part = rows[0]["part"]
    conds = [cond[r][part] for r in readers]
    s = {(x["reader"], x["q"]): x["score"] for x in rows}
    qs = sorted({x["q"] for x in rows})

    def stat(assign):
        t = 0
        for q in qs:
            pr = [rank[pred[part]["q_" + q[2:]][c]] for c in assign]
            sc = [s[r, q] for r in readers]
            mp, ms = sum(pr) / len(pr), sum(sc) / len(sc)
            t += sum((a - mp) * (b - ms) for a, b in zip(pr, sc))
        return t
    seen, rng, hits = stat(conds), random.Random(0), 0
    for _ in range(n):
        c = conds[:]
        rng.shuffle(c)
        hits += stat(c) >= seen - 1e-9
    return {"statistic": round(seen, 3), "p": round((hits + 1) / (n + 1), 4)}


res = {"readers": len(answers), "graders": {"same_score": f"{sum(G[0][k]['score'] == G[1][k]['score'] for k in both)}/{len(both)}",
       "kappa": kappa([G[0][k]["score"] for k in both], [G[1][k]["score"] for k in both]),
       "kappa_lure": kappa([bool(G[0][k]["lure"]) for k in both], [bool(G[1][k]["lure"]) for k in both])}}
for part in ("wend", "post9"):
    R = [x for x in rows if x["part"] == part]
    res[part] = {"by_condition": by(lambda x: x["condition"], R), "by_prediction": by(lambda x: x["predicted"], R),
                 "text_only_by_prediction": by(lambda x: x["predicted"], [x for x in R if x["condition"] != "none"]),
                 "order_test": permute(R), "order_test_without_no_text": permute([x for x in R if x["condition"] != "none"]),
                 "lures": [[x["condition"], x["q"]] for x in R if x["lure"]],
                 "by_question": {q: {c: mean([x["score"] for x in R if x["q"] == q and x["condition"] == c]) for c in pred[part]["q_" + q[2:]]}
                                 for q in sorted({x["q"] for x in R})}}


def disputed():
    """Questions on which the two maps of one text give different answers, and what its readers scored. The second
    map was finished before the readers answered, by an annotator who did not see the first."""
    got = []
    for part, base, conds in (("wend", "wend-catch", ("original",)), ("post9", "mibz2-post9", ("v053", "v058", "v062"))):
        for c in conds:
            d = ROOT / "cases" / (base if part == "wend" else f"{base}/{c}")
            ends = []
            for name in ("a", "b"):
                k = Case(d)
                k.M = read(d / f"M.{name}.json")
                ends.append(timeline(k)[-1].answers)
            for q in ends[0]:
                if (ends[0][q] == "licensed") != (ends[1][q] == "licensed"):
                    z = [x["score"] for x in rows if x["condition"] == c and x["q"][2:] == q[2:] and x["part"] == part]
                    none = [x["score"] for x in rows if x["condition"] == "none" and x["q"][2:] == q[2:] and x["part"] == part]
                    got.append({"text": c, "q": q, "first": ends[0][q], "reviewer": ends[1][q], "readers": mean(z), "no_text": mean(none)})
    return got


res["disputed_between_maps"] = disputed()
print(dumps(res))
