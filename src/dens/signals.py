"""Discourse-marker detection from a lexicon counted on GUM's training partition (CC BY annotations).

p is the share of a form's occurrences annotated as a DM, split by where it stands in its EDU:
i(nitial), s(econd) or m(iddle). See experiments/parser-eval for its accuracy.
"""
import json
from functools import lru_cache
from pathlib import Path

from . import inventory as I

EDGE = set(".,;:!?-–—\"'“”‘’()[]…")


@lru_cache
def lexicon():
    return json.loads((Path(__file__).parent / "data/dm_lexicon.json").read_text(encoding="utf8"))


def tokens(text):
    """(token, start, end) with outer punctuation split off, so 'so,' matches 'so'."""
    out, at = [], 0
    for w in text.split():
        a = text.index(w, at)
        at = b = a + len(w)
        while a < b and text[a] in EDGE:
            out.append((text[a], a, a + 1))
            a += 1
        tail = []
        while b > a and text[b - 1] in EDGE:
            tail.append((text[b - 1], b - 1, b))
            b -= 1
        if a < b:
            out.append((text[a:b], a, b))
        out += reversed(tail)
    return out


def detect(edus, threshold=0.4):
    """[{edu, start, end, text, p, family, relations}] over a list of EDU strings, longest match first."""
    lex, out = lexicon(), []
    for n, text in enumerate(edus, 1):
        toks = tokens(text)
        words = [i for i, t in enumerate(toks) if t[0] not in EDGE]
        used = set()
        for L in range(5, 0, -1):
            for k in range(len(words) - L + 1):
                ids = words[k:k + L]
                if used & set(ids) or ids[-1] - ids[0] != L - 1:
                    continue
                e = lex.get(" ".join(toks[i][0].lower().replace("’", "'") for i in ids))
                p = e and e["p"]["i" if k == 0 else "s" if k == 1 else "m"]
                if p and p >= threshold:
                    used |= set(ids)
                    fam = {}
                    for r, c in e["rel"].items():
                        fam[I.family(r)] = fam.get(I.family(r), 0) + c
                    a, b = toks[ids[0]][1], toks[ids[-1]][2]
                    out.append({"edu": n, "start": a, "end": b, "text": text[a:b], "p": p,
                                "family": max(fam, key=fam.get), "families": fam, "relations": e["rel"]})
    return sorted(out, key=lambda d: (d["edu"], d["start"]))


def orphans(D, edus, threshold=0.4, compatible=0.05):
    """DMs no primary relation accounts for: candidates for a secondary edge, to be judged by an
    annotator. A DM is accounted for if some relation starting at its EDU, or joining it to the left,
    belongs to a family the form signals at least `compatible` of the time."""
    from .erst import children
    out = []
    for d in detect(edus, threshold):
        i, tot = d["edu"], sum(d["families"].values())
        fams = {I.family(r["rel"]) for r in D["relations"] for a, b in children(r) if a == i}
        if not any(d["families"].get(f, 0) / tot >= compatible for f in fams):
            out.append(d)
    return out
