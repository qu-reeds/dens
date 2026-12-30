#!/usr/bin/env python3
"""Check the annotation pages of the built site against the JSON records in cases/.

    uv run --no-project -p 3.13 python docs/scripts/check_annotations.py [--site DIR]

Reads each tree back from the nesting of the built HTML, without the generator's help, and compares
it with D.json: every span, relation label, nucleus, satellite and part, every signal and every
alternative. Every relation and claim of a grounded graph must be listed with its status, every
map entry must have its row, and each public unit must show its own words. A protected case must
show no unit's words and link nowhere for them.

Exits with 1 and lists every problem found.
"""

import argparse
import json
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
    secondary = {e["id"] for e in D.get("secondary", [])}
    for sid in secondary:
        if f"{name}-{sid}" not in doc.by_id:
            problems.append(f"{name}: secondary edge {sid} is missing")
    for edge in [*D["relations"], *D.get("secondary", [])]:
        details = doc.by_id.get(f"{name}-{edge['id']}")
        if details is None:
            continue
        why = next((c for c in details.children if isinstance(c, Element) and "erst-why" in c.classes), None)
        lines = [li.text() for li in why.all(lambda e: e.tag == "li")] if why else []
        for start, n in (("Signal: ", sum(s["on"] == edge["id"] for s in D.get("signals", []))),
                         ("Alternative: ", sum(x.get("on") == edge["id"] for x in D.get("notes", []))),
                         ("Also accepted: ", len(edge.get("alt", [])))):
            if sum(x.startswith(start) for x in lines) != n:
                problems.append(f"{name}: {edge['id']} should list {n} of '{start}'")
    for u in meta["units"]:
        li = doc.by_id.get(f"{name}-{u['id']}")
        if li is None:
            problems.append(f"{name}: unit {u['id']} is missing")
        elif "text" in u and u["text"] not in li.text():
            problems.append(f"{name}: {u['id']} does not show its own words")
        elif "text" not in u and ("text private" not in li.text() or list(li.all(lambda e: e.tag in ("samp", "mark")))):
            problems.append(f"{name}: {u['id']} is protected and shows more than its length and time")


def check_graph(doc, name, folder, problems):
    U = json.loads((folder / "U.json").read_text())
    for x in [*U["claims"], *U["relations"]]:
        li = doc.by_id.get(f"{name}-{x['id']}")
        status = li and next((e.text() for e in li.all(lambda e: "status" in e.classes)), None)
        if status != x["status"]:
            problems.append(f"{name}: {x['id']} shown as {status}, not {x['status']}")
        elif "premises" in x:
            link = next(li.all(lambda e: "grounded-link" in e.classes))
            said = [e.text() for e in link.all(lambda e: e.tag in ("code", "b"))]
            if said != [*x["premises"], x["type"], x["conclusion"]]:
                problems.append(f"{name}: {x['id']} shown as {said}")
    for v in U.get("rivals", []):
        if f"{name}-{v['id']}" not in doc.by_id:
            problems.append(f"{name}: rival {v['id']} is missing")


def check_map(doc, name, folder, meta, problems):
    M = json.loads((folder / "M.json").read_text())["map"]
    label = f"What {meta['title']} conveys"
    found = list(doc.root.all(lambda e: e.attrs.get("aria-label") == label))
    if len(found) != 1:
        problems.append(f"{name}: {len(found)} maps labelled '{label}'")
        return
    rows = [[c for c in tr.children if isinstance(c, Element) and c.tag == "td"]
            for tr in found[0].all(lambda e: e.tag == "tr")][1:]
    shown = [(cells[0].text(), cells[1].text().split(",")[0], [c.text() for c in cells[2].all(lambda e: e.tag == "code")])
             for cells in rows]
    want = [(m.get("edge") or ", ".join(m.get("at", [])) or "nowhere", m["act"], m["u"]) for m in M]
    if shown != want:
        problems.append(f"{name}: the map's rows differ from M.json")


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
                check_graph(pages[0], "-".join(home.relative_to(ROOT / "cases").parts), home, problems)
    print(f"{trees} trees and {len(graphs)} grounded graphs read back and compared", file=sys.stderr)
    for problem in problems:
        print(problem)
    sys.exit(1 if problems or not trees else 0)


if __name__ == "__main__":
    main()
