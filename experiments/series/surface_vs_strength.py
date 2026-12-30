"""Across every sequence of the series: do connectives predict how much is explained?

    DENS_CORPUS=... python experiments/series/surface_vs_strength.py > experiments/series/results.json

Connectives are found by dens.signals over the subtitles inside each sequence's times. Strength, links and levels are
the annotators'. Prints rank correlations with a permutation p-value, and the series totals.
"""
import json
import os
import random
from collections import Counter
from pathlib import Path

from dens.ingest import srt, timed_units
from dens.model import read
from dens.sequences import sec
from dens.signals import detect

HERE = Path(__file__).resolve().parents[2]
CORPUS = Path(os.environ["DENS_CORPUS"]) / "blue-planet-iii"
WHY = {"causal", "explanation", "contingency", "purpose"}


def rank(x):
    o = sorted(range(len(x)), key=x.__getitem__)
    r, i = [0.0] * len(x), 0
    while i < len(o):
        j = i
        while j < len(o) and x[o[j]] == x[o[i]]:
            j += 1
        for k in o[i:j]:
            r[k] = (i + j - 1) / 2
        i = j
    return r


def rho(x, y):
    a, b = rank(x), rank(y)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    return cov / (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** .5


def test(x, y, n=5000):
    r, rng, z, hit = rho(x, y), random.Random(1), list(y), 0
    for _ in range(n):
        rng.shuffle(z)
        hit += abs(rho(x, z)) >= abs(r)
    return {"rho": round(r, 3), "p": round((hit + 1) / (n + 1), 4)}


def partial(x, y, z, n=5000):
    """Rank correlation of x and y once z is held constant."""
    def resid(a, b):
        a, b = rank(a), rank(b)
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        k = sum((p - ma) * (q - mb) for p, q in zip(a, b)) / sum((q - mb) ** 2 for q in b)
        return [p - ma - k * (q - mb) for p, q in zip(a, b)]
    a, b, rng, hit = resid(x, z), resid(y, z), random.Random(1), 0
    cov = lambda a, b: sum(p * q for p, q in zip(a, b)) / (sum(p * p for p in a) * sum(q * q for q in b)) ** .5
    r = cov(a, b)
    for _ in range(n):
        rng.shuffle(b)
        hit += abs(cov(a, b)) >= abs(r)
    return {"rho": round(r, 3), "p": round((hit + 1) / (n + 1), 4)}


rows, tot = [], Counter()
for f in sorted((HERE / "series/blue-planet-iii").glob("*.a.json")):
    S = read(f)
    for q in S["sequences"]:
        cues, _ = srt(CORPUS / f"{S['episode']}.en.srt", sec(q["start"]), sec(q["end"]) + 1)
        edus = [u["text"] for u in timed_units(cues)]
        w = sum(len(e.split()) for e in edus)
        dm = detect(edus)
        rows.append({"id": q["id"], "words": w, "seconds": sec(q["end"]) - sec(q["start"]), "dm": len(dm), "why_dm": sum(d["family"] in WHY for d in dm),
                     "strength": q["strength"], "links": len(q["chain"]), "levels": len(q["levels"]), "reveal": q["reveal"],
                     "human": q["levels"] == ["human"] or "human" in q["levels"]})
        tot.update({f"strength_{q['strength']}": 1, f"reveal_{q['reveal']}": 1, "hedged_explained": int(bool(q["hedged"]) and q["strength"] >= 2), "explained": int(q["strength"] >= 2)})
        tot.update(f"tinbergen_{t}" for t in q["tinbergen"])
        tot.update(f"level_{t}" for t in q["levels"])
        tot.update(f"verb_{l[1]}" for l in q["chain"])
rows = [r for r in rows if r["words"] >= 30]
per = lambda k: [100 * r[k] / r["words"] for r in rows]
col = lambda k: [r[k] for r in rows]
top = [r for r in rows if r["strength"] >= 3]
low = [r for r in rows if r["strength"] <= 1]
mean = lambda x: round(sum(x) / max(len(x), 1), 2)
print(json.dumps({
    "sequences": len(rows), "totals": dict(sorted(tot.items())),
    "why_connectives_per_100_words": {"strength 3-4": mean([100 * r["why_dm"] / r["words"] for r in top]), "strength 0-1": mean([100 * r["why_dm"] / r["words"] for r in low])},
    "strength 3-4 with at most one why-connective": f"{sum(r['why_dm'] <= 1 for r in top)}/{len(top)}",
    "links_per_100_words": {"strength 3-4": mean([100 * r["links"] / r["words"] for r in top]), "strength 0-1": mean([100 * r["links"] / r["words"] for r in low])},
    "spearman_with_strength": {"why_dm_per_100_words": test(per("why_dm"), col("strength")), "all_dm_per_100_words": test(per("dm"), col("strength")),
                               "why_dm_count": test(col("why_dm"), col("strength")), "words": test(col("words"), col("strength")),
                               "why_dm_count, words held constant": partial(col("why_dm"), col("strength"), col("words")),
                               "links, words held constant": partial(col("links"), col("strength"), col("words"))},
    "spearman_with_links_per_100_words": {"why_dm_per_100_words": test(per("why_dm"), per("links"))},
    "rows": [{k: r[k] for k in ("id", "words", "dm", "why_dm", "strength", "links")} for r in rows]}, indent=1))
