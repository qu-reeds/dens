"""Count GUM's training partition into the connective lexicon, then test dens.signals.detect on its test partition.

    python lexicon.py GUM_DIR [--write src/dens/data/dm_lexicon.json] > results.json

GUM's annotations are CC BY 4.0. The lexicon holds counts of closed-class forms and no running text.
"""
import argparse
import collections
import glob
import html
import json
import re

from dens import inventory as I, signals
from dens.ingest import segment

DM = ("dm", "orphan")
PUNCT = set(",.;:-–—(\"'“‘[")


def splits(gum):
    out, cur = {}, None
    for line in open(f"{gum}/splits.md", encoding="utf8"):
        if line.startswith("## "):
            cur = line[3:].strip()
        if m := re.search(r"\* (\w+)", line):
            out[m[1]] = cur
    return out


def load(path):
    t = open(path, encoding="utf8").read()
    seg = re.findall(r'<segment id="(\d+)"(?: parent="(\d+)")?(?: relname="([^"]+)")?[^>]*>(.*?)</segment>', t, re.S)
    grp = re.findall(r'<group id="(\d+)" type="(\w+)"(?: parent="(\d+)")?(?: relname="([^"]+)")?', t)
    toks, owner = [], []
    for i, _, _, x in seg:
        for w in html.unescape(x).split():
            toks.append(w)
            owner.append(int(i))
    rel = {i: r for i, _, r, _ in seg} | {i: r for i, _, _, r in grp}
    sec = {s: r for s, r in re.findall(r'<secedge id="([^"]+)"[^>]*relname="([^"]+)"', t)}
    gold = {}
    for src, ty, _, ids in re.findall(r'<signal source="([^"]+)" type="(\w+)" subtype="([^"]+)" tokens="([^"]*)"', t):
        if ty in DM and ids:
            gold[tuple(int(x) - 1 for x in ids.split(","))] = (ty, (sec if "-" in src else rel).get(src) or "?")
    return {"toks": toks, "owner": owner, "gold": gold, "edus": [" ".join(html.unescape(x).split()) for _, _, _, x in seg],
            "secondary": len(sec), "relations": rel}


def place(d, i):
    j = i - 1
    while j >= 0 and d["owner"][j] == d["owner"][i] and d["toks"][j] in PUNCT:
        j -= 1
    if j < 0 or d["owner"][j] != d["owner"][i]:
        return "i"
    return "s" if j - 1 < 0 or d["owner"][j - 1] != d["owner"][i] else "m"


def build(docs):
    rel, occ, hit = collections.defaultdict(collections.Counter), collections.Counter(), collections.Counter()
    for d in docs:
        for ids, (_, r) in d["gold"].items():
            rel[" ".join(d["toks"][i].lower() for i in ids)][r] += 1
    rel.pop("___", None)
    for d in docs:
        low = [t.lower() for t in d["toks"]]
        for n in range(1, 6):
            for i in range(len(low) - n + 1):
                w = " ".join(low[i:i + n])
                if w in rel and d["owner"][i] == d["owner"][i + n - 1]:
                    occ[w, place(d, i)] += 1
                    hit[w, place(d, i)] += tuple(range(i, i + n)) in d["gold"]
    return {w: {"n": sum(c.values()), "p": {q: round((hit[w, q] + .2) / (occ[w, q] + 1), 3) for q in "ism"}, "rel": dict(c.most_common(6))}
            for w, c in rel.items() if sum(c.values()) >= 2 and re.search("[a-z]", w)}


def test(docs, threshold):
    """dens.signals.detect, run on EDU text as a user would run it."""
    n = collections.Counter()
    for d in docs:
        if any("___" in e for e in d["edus"]):          # Reddit text is withheld from GUM
            continue
        gold = collections.defaultdict(collections.Counter)
        for ids, (_, r) in d["gold"].items():
            gold[d["owner"][ids[0]]][" ".join(d["toks"][i].lower() for i in ids), I.family(r)] += 1
            n["gold"] += 1
        for x in signals.detect(d["edus"], threshold):
            n["pred"] += 1
            w = x["text"].lower().replace("’", "'")
            k = next((k for k in gold[x["edu"]] if k[0].replace(" '", "'").replace("’", "'") == w), None)
            if k:
                n["hit"] += 1
                n["family"] += k[1] == x["family"]
                gold[x["edu"]][k] -= 1
                gold[x["edu"]] += collections.Counter()
    p, r = n["hit"] / n["pred"], n["hit"] / n["gold"]
    return {"threshold": threshold, "precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3),
            "family_given_found": round(n["family"] / n["hit"], 3), "gold": n["gold"]}


def segmenter(docs):
    """The rule segmenter inside sentences-as-given: how many gold EDU starts it finds."""
    n = collections.Counter()
    for d in docs:
        if any("___" in e for e in d["edus"]):
            continue
        text, starts = "", set()
        for e in d["edus"]:
            text += " " if text else ""
            starts.add(len(text))
            text += e
        got = set(segment(text))
        n["hit"] += len(starts & got)
        n["gold"] += len(starts)
        n["pred"] += len(got)
    p, r = n["hit"] / n["pred"], n["hit"] / n["gold"]
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3), "gold": n["gold"]}


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("gum")
    a.add_argument("--write")
    a = a.parse_args()
    sp = splits(a.gum)
    docs = collections.defaultdict(list)
    for f in sorted(glob.glob(f"{a.gum}/rst/rstweb/*.rs4")):
        docs[sp.get(f.split("/")[-1][:-4], "train")].append(load(f))
    if a.write:
        json.dump(build(docs["train"]), open(a.write, "w"), indent=0, sort_keys=True, ensure_ascii=False)
        signals.lexicon.cache_clear()
    fam, with_dm = collections.Counter(), collections.Counter()
    for d in docs["train"]:
        for r in d["relations"].values():
            if r and r != "span":
                fam[I.family(r)] += 1
        for ty, r in d["gold"].values():
            with_dm[I.family(r)] += ty == "dm"
    print(json.dumps({"documents": {k: len(v) for k, v in docs.items()}, "forms": len(signals.lexicon()),
                      "train_edus": sum(len(d["edus"]) for d in docs["train"]), "train_secondary_edges": sum(d["secondary"] for d in docs["train"]),
                      "dev": [test(docs["dev"], t) for t in (.3, .4, .5, .6)], "test": test(docs["test"], .4), "segmenter_test": segmenter(docs["test"]),
                      "dms_per_relation": {k: round(with_dm[k] / fam[k], 2) for k in sorted(fam)}}, indent=1))


main()
