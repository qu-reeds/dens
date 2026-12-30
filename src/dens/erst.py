"""D: validate an eRST graph, export it as rs4 (rstWeb/GUM), and align signals to tokens.

Relations are spans over EDU ordinals (1-based, inclusive):
  {"id": "r1", "rel": "causal-cause", "nucleus": [1, 2], "satellite": [3, 3]}
  {"id": "r2", "rel": "joint-list", "parts": [[1, 1], [2, 3]]}
A span is a node iff it is one EDU or the full extent of some relation. The primary tree is the set
of relations; secondary edges may only join nodes that already exist (eRST constraint 4).
"""
from html import escape

from . import inventory as I


def extent(r):
    spans = r["parts"] if "parts" in r else [r["nucleus"], r["satellite"]]
    return [min(a for a, _ in spans), max(b for _, b in spans)]


def children(r):
    return sorted(r["parts"] if "parts" in r else [r["nucleus"], r["satellite"]])


def nodes(D, n):
    return {(i, i) for i in range(1, n + 1)} | {tuple(extent(r)) for r in D["relations"]}


def check(D, n):
    """Return a list of violations. An empty list means a well-formed eRST graph over n EDUs."""
    bad, seen, ids = [], {}, set()
    for r in D["relations"]:
        rid = r.get("id", "?")
        if rid in ids:
            bad.append(f"{rid}: duplicate id")
        ids.add(rid)
        lab = r.get("rel")
        if lab not in I.RELATIONS:
            bad.append(f"{rid}: '{lab}' is not an eRST relation")
        multi = "parts" in r
        if multi != (lab in I.MULTINUC):
            bad.append(f"{rid}: {lab} is {'multinuclear' if lab in I.MULTINUC else 'nucleus-satellite'}")
        if multi and len(r["parts"]) < 2:
            bad.append(f"{rid}: a multinuclear relation needs two parts")
        ch = children(r)
        for a, b in ch:
            if not 1 <= a <= b <= n:
                bad.append(f"{rid}: span [{a}, {b}] outside 1..{n}")
        for (a, b), (c, d) in zip(ch, ch[1:]):
            if c != b + 1:
                bad.append(f"{rid}: parts [{a}, {b}] and [{c}, {d}] are not adjacent (the primary tree is projective)")
        ext = tuple(extent(r))
        if ext in seen:
            bad.append(f"{rid}: span {list(ext)} already built by {seen[ext]}")
        seen[ext] = rid
    if n > 1 and (1, n) not in seen:
        bad.append(f"no relation spans the whole text [1, {n}]")
    ok = nodes(D, n)
    used = {}
    for r in D["relations"]:
        for c in children(r):
            c = tuple(c)
            if c not in ok:
                bad.append(f"{r['id']}: [{c[0]}, {c[1]}] is not an EDU or an existing node")
            if c in used:
                bad.append(f"{r['id']}: node {list(c)} already has a parent ({used[c]})")
            used[c] = r["id"]
    for node in ok:
        if node != (1, n) and node not in used and n > 1:
            bad.append(f"node {list(node)} is not attached to the tree")
    sig = {}
    for s in D.get("signals", []):
        if s["type"] not in I.SIGNALS or s["subtype"] not in I.SIGNALS[s["type"]]:
            bad.append(f"signal {s.get('id')}: unknown type {s['type']}/{s['subtype']}")
        sig.setdefault(s["on"], []).append(s)
    pairs = set()
    for e in D.get("secondary", []):
        a, b = tuple(e["source"]), tuple(e["target"])
        if e["id"] in ids:
            bad.append(f"{e['id']}: duplicate id")
        ids.add(e["id"])
        if e["rel"] not in I.RELATIONS:
            bad.append(f"{e['id']}: '{e['rel']}' is not an eRST relation")
        if a == b:
            bad.append(f"{e['id']}: secondary edge from a node to itself (constraint 3)")
        if (a, b) in pairs:
            bad.append(f"{e['id']}: second secondary edge on the same path (constraint 2)")
        pairs.add((a, b))
        for x in (a, b):
            if x not in ok:
                bad.append(f"{e['id']}: {list(x)} is not an existing node (constraint 4)")
        if not any((s["type"], s["subtype"]) in I.SECONDARY_LICENCES for s in sig.get(e["id"], [])):
            bad.append(f"{e['id']}: no orphan DM or morphosyntactic signal licenses it (constraint 1)")
    for s in D.get("signals", []):
        if s["on"] not in ids:
            bad.append(f"signal {s.get('id')}: edge {s['on']} does not exist")
        if s["type"] == "orphan" and s["on"] not in {e["id"] for e in D.get("secondary", [])}:
            bad.append(f"signal {s.get('id')}: an orphan DM belongs on a secondary edge")
    return bad


def locate_signals(D, edus):
    """Turn quoted signal text into character offsets. Raises if the text is not in the EDU."""
    by = {u["id"]: u for u in edus}
    for s in D.get("signals", []):
        if "text" in s and s.get("edu"):
            at = by[s["edu"]]["text"].find(s["text"])
            if at < 0:
                raise ValueError(f"signal {s.get('id')}: '{s['text']}' is not in {s['edu']}")
            s["start"], s["end"] = at, at + len(s["text"])
    return D


def to_rs4(D, edus):
    """rs4 for rstWeb. Tokens are whitespace tokens, numbered through the text as in GUM."""
    n = len(edus)
    gid = {}
    nxt = n + 1
    for r in sorted(D["relations"], key=lambda r: extent(r)[1] - extent(r)[0]):
        gid[tuple(extent(r))] = nxt
        nxt += 1

    def ref(span):
        return span[0] if span[0] == span[1] else gid[tuple(span)]
    parent, kind, edge = {}, {}, {}
    for r in D["relations"]:
        g = gid[tuple(extent(r))]
        if "parts" in r:
            kind[g] = "multinuc"
            for p in r["parts"]:
                parent[ref(p)] = (g, r["rel"])
            edge[r["id"]] = str(ref(r["parts"][-1]))
        else:
            kind[g] = "span"
            parent[ref(r["nucleus"])] = (g, "span")
            parent[ref(r["satellite"])] = (ref(r["nucleus"]), r["rel"])
            edge[r["id"]] = str(ref(r["satellite"]))
    sec = []
    for e in D.get("secondary", []):
        a, b = ref(e["source"]), ref(e["target"])
        edge[e["id"]] = f"{a}-{b}"
        sec.append(f'\t\t\t<secedge id="{a}-{b}" source="{a}" target="{b}" relname="{e["rel"]}"/>')

    def attrs(i):
        return f' parent="{parent[i][0]}" relname="{parent[i][1]}"' if i in parent else ""
    tok0, first = 1, {}
    for u in edus:
        first[u["id"]] = tok0
        tok0 += len(u.get("text", "_").split())
    sigs = []
    for s in D.get("signals", []):
        t = ""
        if s.get("edu") and "start" in s:
            text = next(u for u in edus if u["id"] == s["edu"]).get("text")
            if text:
                a = len(text[:s["start"]].split())
                k = len(text[s["start"]:s["end"]].split())
                t = ",".join(str(first[s["edu"]] + a + j) for j in range(k))
        sigs.append(f'\t\t\t<signal source="{edge[s["on"]]}" type="{s["type"]}" subtype="{s["subtype"]}" tokens="{t}"/>')
    rels = sorted({(r["rel"], "multinuc" if "parts" in r else "rst") for r in D["relations"]})
    out = ["<rst>", "\t<header>", "\t\t<relations>"]
    out += [f'\t\t\t<rel name="{a}" type="{b}"/>' for a, b in rels]
    out += ["\t\t</relations>", "\t\t<sigtypes>"]
    out += [f'\t\t\t<sig type="{k}" subtypes="{";".join(sorted(v))}"/>' for k, v in I.SIGNALS.items()]
    out += ["\t\t</sigtypes>", "\t</header>", "\t<body>"]
    out += [f'\t\t<segment id="{i}"{attrs(i)}>{escape(u.get("text", "_"))}</segment>' for i, u in enumerate(edus, 1)]
    out += [f'\t\t<group id="{g}" type="{kind[g]}"{attrs(g)}/>' for g in sorted(kind)]
    if sec:
        out += ["\t\t<secedges>", *sec, "\t\t</secedges>"]
    if sigs:
        out += ["\t\t<signals>", *sigs, "\t\t</signals>"]
    return "\n".join(out + ["\t</body>", "</rst>", ""])


def parseval(gold, pred, coarse=False):
    """Original Parseval on two graphs over the same EDUs: matched spans, +nuclearity, +relation, +both.
    N-ary multinuclear nodes are right-binarised first so the two sides are comparable."""
    def bins(D):
        out = {}
        for r in D["relations"]:
            lab = I.family(r["rel"]) if coarse else r["rel"]
            if "parts" in r:
                ps = children(r)
                for i in range(len(ps) - 1):
                    out[(ps[i][0], ps[-1][1])] = ("NN", lab)
            else:
                out[tuple(extent(r))] = ("NS" if r["nucleus"] < r["satellite"] else "SN", lab)
        return out
    g, p = bins(gold), bins(pred)
    hit = [k for k in g if k in p]
    c = {"S": len(hit), "N": sum(g[k][0] == p[k][0] for k in hit), "R": sum(g[k][1] == p[k][1] for k in hit),
         "F": sum(g[k] == p[k] for k in hit)}
    return {k: v / max(len(g), 1) for k, v in c.items()} | {"nodes": len(g)}
