"""Agreement between two annotations of the same units, reported before any adjudication."""
from collections import Counter

from . import inventory as I
from .erst import parseval


def f1(a, b):
    a, b = Counter(a), Counter(b)
    if not a and not b:
        return {"f1": None, "a": 0, "b": 0, "both": 0}
    hit = sum((a & b).values())
    return {"f1": round(2 * hit / max(sum(a.values()) + sum(b.values()), 1), 3), "a": sum(a.values()), "b": sum(b.values()), "both": hit}


def discourse(A, B):
    """Primary S/N/R/F as mutual F1 (fine and coarse labels), then secondary edges and signals."""
    out = {}
    for name, coarse in (("fine", False), ("coarse", True)):
        x, y = parseval(A, B, coarse), parseval(B, A, coarse)
        out[name] = {k: round(2 * x[k] * y[k] / (x[k] + y[k]), 3) if x[k] + y[k] else 0.0 for k in "SNRF"}
    span = lambda e: (tuple(sorted((tuple(e["source"]), tuple(e["target"])))))
    out["secondary_span"] = f1([span(e) for e in A.get("secondary", [])], [span(e) for e in B.get("secondary", [])])
    out["secondary_full"] = f1([(*map(tuple, (e["source"], e["target"])), e["rel"]) for e in A.get("secondary", [])],
                               [(*map(tuple, (e["source"], e["target"])), e["rel"]) for e in B.get("secondary", [])])
    sig = lambda D: [(s["type"], s.get("edu")) for s in D.get("signals", [])]
    out["signals"] = f1(sig(A), sig(B))
    out["dm"] = f1([(s["edu"], s.get("text", s.get("start"))) for s in A.get("signals", []) if s["type"] in ("dm", "orphan")],
                   [(s["edu"], s.get("text", s.get("start"))) for s in B.get("signals", []) if s["type"] in ("dm", "orphan")])
    inf = lambda D: [tuple(sorted(map(tuple, (r["nucleus"], r["satellite"])))) for r in D["relations"] if r["rel"] in I.INFERENTIAL]
    out["inferential_spans"] = f1(inf(A), inf(B))
    return out


def disagreements(A, B):
    """Every primary span both annotators built but labelled differently, and those only one built."""
    from .erst import extent
    a = {tuple(extent(r)): r for r in A["relations"]}
    b = {tuple(extent(r)): r for r in B["relations"]}
    lab = lambda r: r["rel"] + ("" if "parts" in r else " NS" if r["nucleus"] < r["satellite"] else " SN")
    return {"labels": [[list(k), lab(a[k]), lab(b[k])] for k in sorted(a) if k in b and lab(a[k]) != lab(b[k])],
            "only_a": [[list(k), lab(a[k])] for k in sorted(set(a) - set(b))],
            "only_b": [[list(k), lab(b[k])] for k in sorted(set(b) - set(a))]}


def kappa(a, b):
    """Cohen's kappa over paired labels."""
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0


def mapping(A, B):
    """Two maps of one text: which elements each says are available, and by which act."""
    def acts(M):
        out = {}
        for m in M["map"]:
            for x in m.get("u", []):
                out.setdefault(x, set()).add(m["act"])
        order = ["states", "exhibits", "implies", "asks", "omits"]
        return {x: min(v, key=order.index) for x, v in out.items()}
    a, b = acts(A), acts(B)
    every = sorted(set(a) | set(b))
    got = lambda d, x: d.get(x, "omits") in I.DISCLOSING
    firm = lambda d, x: d.get(x, "omits") in I.STRICT
    return {"elements": len(every),
            "available": {"agree": sum(got(a, x) == got(b, x) for x in every), "kappa": kappa([got(a, x) for x in every], [got(b, x) for x in every])},
            "available_strict": {"agree": sum(firm(a, x) == firm(b, x) for x in every), "kappa": kappa([firm(a, x) for x in every], [firm(b, x) for x in every])},
            "differ": {x: [a.get(x, "-"), b.get(x, "-")] for x in every if a.get(x, "omits") != b.get(x, "omits")}}
