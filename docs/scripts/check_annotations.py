#!/usr/bin/env python3
"""Check the annotation pages of the built site against the JSON records in cases/.

    uv run --no-project -p 3.13 python docs/scripts/check_annotations.py [--site DIR]

Reads the built HTML back without the generator's help and compares it with the records:

- D.json: every span, label, nucleus, satellite and part, every secondary edge, signal, highlighted
  word and alternative, and every span that was not kept;
- U.json: every claim, relation, rival and source of evidence, and every edge of the drawing;
- M.json: every row, with its verdict, hedge and note, and the differences between annotators.

In a protected case each unit must show exactly its length and time, and a note or gloss with a
quotation mark must show the marker instead. Narration repeated without quotation marks is beyond
this check: run `dens leakcheck` for that.

Exits with 1 and lists every problem found.
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOID = {"br", "hr", "img", "input", "link", "meta", "path", "rect", "source", "wbr"}


class Element:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []
        self.classes = (self.attrs.get("class") or "").split()

    def all(self, test):
        for c in self.children:
            if isinstance(c, Element):
                if test(c):
                    yield c
                yield from c.all(test)

    def text(self):
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def child(self, tag):
        return next(c for c in self.children if isinstance(c, Element) and c.tag == tag)


class Document(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = self.at = Element("", (), None)
        self.feed(html)
        self.by_id = {e.attrs["id"]: e for e in self.root.all(lambda e: "id" in e.attrs)}

    def handle_starttag(self, tag, attrs):
        e = Element(tag, attrs, self.at)
        self.at.children.append(e)
        if tag not in VOID:
            self.at = e

    def handle_startendtag(self, tag, attrs):
        self.at.children.append(Element(tag, attrs, self.at))

    def handle_endtag(self, tag):
        e = self.at
        while e.parent and e.tag != tag:
            e = e.parent
        if e.parent:
            self.at = e.parent

    def handle_data(self, data):
        self.at.children.append(data)


def role(item):
    found = next(item.all(lambda e: "erst-role" in e.classes), None)
    return found.text() if found else ""


def read_tree(li, prefix, built):
    """The units under one list item, in order. Records each relation found on the way down."""
    if "erst-edu" in li.classes:
        return [li.attrs["id"].removeprefix(prefix)]
    branch = li.child("details")
    parts = [(role(x), read_tree(x, prefix, built))
             for x in branch.children[-1].children if isinstance(x, Element)]
    label = next(branch.child("summary").all(lambda e: "erst-rel" in e.classes)).text()
    built[branch.attrs["id"].removeprefix(prefix)] = (label, parts)
    return [u for _, units in parts for u in units]


def expected(r, edus):
    def units(span):
        return edus[span[0] - 1:span[1]]
    if "parts" in r:
        ps = sorted(r["parts"])
        return r["rel"], [(f"part {i} of {len(ps)}", units(p)) for i, p in enumerate(ps, 1)]
    return r["rel"], [(x, units(s)) for s, x in sorted([(r["nucleus"], "nucleus"), (r["satellite"], "satellite")])]


WITHHELD = "withheld here"
QUOTE = re.compile(r"""(^|[^\w])'|["‘“”„«»‹›`]""")


def squash(text):
    return " ".join(text.replace("`", "").split())


def same(problems, where, shown, want):
    if shown != want:
        problems.append(f"{where}: shown as {shown}, not {want}")


def said(text, protected):
    """What the page should show for an annotator's words."""
    return WITHHELD if protected and QUOTE.search(text) else squash(text)


def has(problems, where, element, wanted):
    """The element's text contains each wanted string, and a marker only if one is wanted."""
    text = squash(element.text()) if element else ""
    for w in wanted:
        if squash(w) not in text:
            problems.append(f"{where}: does not show '{w}'")
    if (WITHHELD in text) != (WITHHELD in wanted):
        problems.append(f"{where}: a withheld marker is missing or unexpected")


def label(alt):
    name, _, order = alt.partition(" ")
    return name + {"NS": " (nucleus first)", "SN": " (satellite first)", "": ""}[order]


def check_tree(doc, name, folder, meta, problems):
    D = json.loads((folder / "D.json").read_text())
    box = doc.by_id[f"{name}-tree"]
    edus = [u["id"] for u in meta["units"] if u.get("kind", "edu") == "edu"]
    built = {}
    shown = read_tree(box.child("ul").child("li"), f"{name}-", built)
    if shown != edus:
        problems.append(f"{name}: units shown as {shown}, not {edus}")
    want = {r["id"]: expected(r, edus) for r in D["relations"]}
    for rid in sorted(want.keys() | built.keys()):
        if want.get(rid) != built.get(rid):
            problems.append(f"{name}: {rid} shown as {built.get(rid)}, not {want.get(rid)}")
    protected = "rights" in meta

    def words(span):
        a, b = edus[span[0] - 1], edus[span[1] - 1]
        return a if a == b else f"{a}–{b}"

    for e in D.get("secondary", []):
        li = doc.by_id.get(f"{name}-{e['id']}")
        shown = li and next(li.all(lambda x: x.tag == "b")).text(), li and [
            a.text() for a in li.children if isinstance(a, Element) and a.tag == "a"]
        same(problems, f"{name} {e['id']}", shown, (e["rel"], [words(e["source"]), words(e["target"])]))
    for edge in [*D["relations"], *D.get("secondary", [])]:
        details = doc.by_id.get(f"{name}-{edge['id']}")
        if details is None:
            continue
        why = next((c for c in details.children if isinstance(c, Element) and "erst-why" in c.classes), None)
        shown = [squash(li.text()) for li in why.all(lambda e: e.tag == "li")] if why else []
        want = []
        for g in D.get("signals", []):
            if g["on"] == edge["id"]:
                kind = g["type"] if g["type"] == g["subtype"] else f"{g['type']}, {g['subtype'].replace('_', ' ')}"
                want.append(squash(f"Signal: {kind}" + (f" at {g['edu']}" if g.get("edu") else "")
                                   + (f": {g['text']}" if g.get("text") else "")))
        want += [f"Alternative: {label(n['alt'])} — {said(n['why'], protected)}"
                 for n in D.get("notes", []) if n.get("on") == edge["id"]]
        want += [f"Also accepted: {label(a)}" for a in edge.get("alt", [])]
        same(problems, f"{name} {edge['id']} evidence", [x.split(" here:")[0] + " here" if WITHHELD in x else x for x in shown], want)
    unkept = [n for n in D.get("notes", []) if "span" in n]
    if unkept:
        found = [squash(li.text()) for d in box.children if isinstance(d, Element) and d.tag == "details"
                 and "not kept" in d.child("summary").text() for li in d.all(lambda e: e.tag == "li")]
        same(problems, f"{name} spans not kept", found,
             [f"{label(n['alt'])} over {words(n['span'])} — {said(n['why'], protected)}" for n in unkept])
    for u in meta["units"]:
        li = doc.by_id.get(f"{name}-{u['id']}")
        if li is None:
            problems.append(f"{name}: unit {u['id']} is missing")
        elif "text" not in u:
            start, end = (f"{int(t) // 60}:{int(t) % 60:02d}" for t in (u["t"], u["t1"]))
            same(problems, f"{name} {u['id']}", squash(li.text()).removeprefix(role(li)).strip(),
                 f"{u['id']} {u['n']} word{'' if u['n'] == 1 else 's'}, {start}–{end} · text private")
        elif u.get("kind", "edu") == "edu":
            shown = next(li.all(lambda e: e.tag == "samp"))
            same(problems, f"{name} {u['id']}", shown.text(), u["text"])
            lit = "".join("\1" * len(c) if isinstance(c, str) else "\2" * len(c.text()) for c in shown.children)
            want = ["\1"] * len(u["text"])
            for g in D.get("signals", []):
                if g.get("edu") == u["id"] and g.get("text"):
                    at = u["text"].index(g["text"])
                    want[at:at + len(g["text"])] = "\2" * len(g["text"])
            if lit != "".join(want):
                problems.append(f"{name} {u['id']}: the wrong words are highlighted")
        else:
            same(problems, f"{name} {u['id']}", li.child("pre").text().strip(), u["text"].strip())


def check_graph(doc, name, folder, protected, problems):
    U = json.loads((folder / "U.json").read_text())
    for x in [*U["claims"], *U["relations"]]:
        where, li = f"{name} {x['id']}", doc.by_id.get(f"{name}-{x['id']}")
        if li is None:
            problems.append(f"{where}: missing")
            continue
        same(problems, where, next(li.all(lambda e: "status" in e.classes)).text(), x["status"])
        has(problems, where, li, [said(x["gloss"], protected), x.get("kind", x.get("type")),
                                  *([said(x["conditions"], protected)] if x.get("conditions") else []),
                                  *([said(x["note"], protected)] if x.get("note") else []),
                                  *(["Evidence: " + ", ".join(x["evidence"])] if x.get("evidence") else [])])
        if "premises" in x:
            link = next(li.all(lambda e: "grounded-link" in e.classes))
            same(problems, where, [e.text() for e in link.all(lambda e: e.tag in ("code", "b"))],
                 [*x["premises"], x["type"], x["conclusion"]])
    for v in U.get("rivals", []):
        out = "; or ".join(" with ".join(g) for g in v.get("excluded_by", []))
        has(problems, f"{name} {v['id']}", doc.by_id.get(f"{name}-{v['id']}"),
            [said(v["gloss"], protected), f"Excluded by {out}." if out else "Still live."])
    for e in U.get("evidence", []):
        has(problems, f"{name} {e['id']}", doc.by_id.get(f"{name}-{e['id']}"),
            [e[k] for k in ("kind", "source", "anchor", "supports", "limits") if e.get(k)])
    drawn = [tuple(p.attrs["data-edge"].split()) for p in doc.by_id[f"{name}-graph"].all(lambda e: "data-edge" in e.attrs)]
    want = [(a, r["id"]) for r in U["relations"] for a in r["premises"]] + [(r["id"], r["conclusion"]) for r in U["relations"]]
    same(problems, f"{name} drawing", sorted(drawn), sorted(want))
    boxes = {t.text() for t in doc.by_id[f"{name}-graph"].all(lambda e: e.tag == "text")}
    same(problems, f"{name} drawing's boxes", boxes, {x for edge in want for x in edge})


def check_map(doc, name, folder, meta, problems):
    M = json.loads((folder / "M.json").read_text())
    protected = "rights" in meta
    title = f"What {meta['title']} conveys"
    found = list(doc.root.all(lambda e: e.attrs.get("aria-label") == title))
    if len(found) != 1:
        problems.append(f"{name}: {len(found)} maps labelled '{title}'")
        return
    rows = [[c for c in tr.children if isinstance(c, Element) and c.tag == "td"]
            for tr in found[0].all(lambda e: e.tag == "tr")][1:]
    same(problems, f"{name} map length", len(rows), len(M["map"]))
    for m, cells in zip(M["map"], rows):
        hedge = {None: "", True: ", hedged", False: ", without a hedge"}[m.get("hedged")]
        items = [c.text() for c in cells[2].all(lambda e: e.tag == "code")]
        shown = [cells[0].text(), cells[1].text(), items or cells[2].text(), squash(cells[3].text()).split(" here:")[0]]
        note = said(m["note"], protected).removesuffix(" here") if m.get("note") else ""
        same(problems, f"{name} {m.get('id')}", shown,
             [m.get("edge") or ", ".join(m.get("at", [])) or "nowhere", m["act"] + hedge, m["u"] or m.get("verdict", ""), note])
    U = json.loads(next(p for p in (folder / "U.json", folder.parent / "U.json") if p.exists()).read_text())
    status = {x["id"]: x["status"] for x in [*U["claims"], *U["relations"]]}
    weak = {"hypothesis", "unsupported", "contradicted"}
    same(problems, f"{name} weak statuses", [e.text() for e in found[0].all(lambda e: "grounded-weak" in e.classes)],
         [status[x] for m in M["map"] for x in m["u"] if status.get(x) in weak])
    listed = [squash(li.text()) for li in found[0].parent.all(lambda e: e.tag == "li")]
    want = []
    for x, d in (M.get("reviewer_differs") or {}).items():
        pair = [d["first"], d["reviewer"]] if isinstance(d, dict) else d
        want.append("{}: first annotator {}, reviewer {}".format(x, *("no entry" if a == "-" else a for a in pair)))
    same(problems, f"{name} differences", listed, want + [said(x, protected) for x in M.get("changed", [])])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default=str(ROOT / "site"))
    site = Path(parser.parse_args().site)
    docs = [Document(p.read_text()) for p in sorted((site / "cases").glob("*/index.html"))]
    problems, trees, graphs = [], 0, set()
    for path in sorted((ROOT / "cases").rglob("case.json")):
        folder = path.parent
        if not (folder / "D.json").exists():
            continue
        name, meta = "-".join(folder.relative_to(ROOT / "cases").parts), json.loads(path.read_text())
        pages = [d for d in docs if f"{name}-tree" in d.by_id]
        if len(pages) != 1:
            problems.append(f"{name}: its tree is on {len(pages)} pages, not 1")
            continue
        check_tree(pages[0], name, folder, meta, problems)
        trees += 1
        if (folder / "M.json").exists():
            check_map(pages[0], name, folder, meta, problems)
            home = folder if (folder / "U.json").exists() else folder.parent
            if home not in graphs:
                graphs.add(home)
                check_graph(pages[0], "-".join(home.relative_to(ROOT / "cases").parts), home, "rights" in meta, problems)
    print(f"{trees} trees and {len(graphs)} grounded graphs read back and compared", file=sys.stderr)
    for problem in problems:
        print(problem)
    sys.exit(1 if problems or not trees else 0)


if __name__ == "__main__":
    main()
