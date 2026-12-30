#!/usr/bin/env python3
"""Render the public pilot cases as HTML fragments for the annotation pages.

    uv run --no-project -p 3.13 python docs/scripts/build_annotations.py [--out DIR]

Reads cases/ and nothing else: the JSON records are the only source, and nothing is annotated
or copied by hand. Writes docs/generated/ (ignored by Git), which the pages under
docs/site/cases/ include as snippets:

- CASE.tree.html   the eRST tree in D.json, as nested lists that open and close without scripts;
- CASE.map.html    what the text conveys (M.json), pointing into the tree and the grounded graph;
- CASE.graph.html  the grounded graph (U.json): a drawing, and the same content as lists.

A case with any `rights` value, or sourced from the private corpus, shows IDs, times, lengths and
structure only. The build stops if such a case carries text, and a note or gloss that contains a
quotation is replaced by a marker. That can't recognise narration repeated without quotation marks:
`dens leakcheck` is the guard for that.
The private corpus is never opened, even when DENS_CORPUS is set.
"""

import argparse
import re
import shutil
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dens import erst, ground, inventory as I  # noqa: E402
from dens.model import read  # noqa: E402

SOURCE = "https://github.com/qu-reeds/dens/blob/master/"
# Any quotation mark, but not an apostrophe inside or after a word.
QUOTES = re.compile(r"""(?<!\w)'|["‘“”„«»‹›`]""")
WITHHELD = "withheld here: this quotes the narration"


class Protected(ValueError):
    """A protected case carries something that must stay in the private corpus."""


def load(path):
    """One case as plain dicts. U is looked up in the parent, as dens.model.Case does.

    Case itself is not used: it reads text from DENS_CORPUS when that is set.
    """
    case = {"path": path, "meta": read(path / "case.json")}
    for name in ("D", "M", "U"):
        places = [path, path.parent] if name == "U" else [path]
        found = next((p / f"{name}.json" for p in places if (p / f"{name}.json").exists()), None)
        case[name] = read(found) if found else None
        case[f"{name}_path"] = found
    units = case["meta"]["units"]
    case["edus"] = [u for u in units if u.get("kind", "edu") == "edu"]
    case["protected"] = is_protected(case["meta"])
    if case["protected"]:
        carriers = [u["id"] for u in units if "text" in u]
        carriers += [s["id"] for s in (case["D"] or {}).get("signals", []) if "text" in s]
        if carriers:
            raise Protected(f"{path}: protected, but text is present on {', '.join(carriers)}")
    elif any("text" not in u for u in units):
        raise Protected(f"{path}: units without text, and no `rights` saying why")
    if case["D"]:
        problems = erst.check(case["D"], len(case["edus"]))
        if problems:
            raise ValueError(f"{path}/D.json: " + "; ".join(problems))
    return case


def is_protected(meta):
    """Any statement of rights protects a case, however worded, and so does its source."""
    return (bool(meta.get("rights"))
            or "dens-corpus" in str(meta.get("source", {}).get("repo", "")))


def slug(path):
    """cases/mibz2-post9/v053 -> mibz2-post9-v053: file name and anchor prefix."""
    return "-".join(path.relative_to(ROOT / "cases").parts)


def prose(text):
    """Escaped text, with `code` as code."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(text, quote=False))


def quotes(case, text):
    return case["protected"] and bool(QUOTES.search(text))


def note(case, text):
    if quotes(case, text):
        return f'<em class="withheld">{WITHHELD}</em>'
    return prose(text)


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


# --- D: the discourse tree ---------------------------------------------------------------------

def span_label(case, span):
    a, b = (case["edus"][i - 1]["id"] for i in span)
    return a if a == b else f"{a}–{b}"


def anchors(case):
    """Every node of the tree, by span: an EDU, or the relation that builds the span."""
    at = {(i, i): u["id"] for i, u in enumerate(case["edus"], 1)}
    return at | {tuple(erst.extent(r)): r["id"] for r in case["D"]["relations"]}


def node_link(case, span):
    return f'<a href="#{slug(case["path"])}-{anchors(case)[tuple(span)]}">{span_label(case, span)}</a>'


def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def edu(case, unit):
    """The unit's own words with its signals marked; or, if protected, what may be shown."""
    if case["protected"]:
        when = f", {clock(unit['t'])}–{clock(unit['t1'])}" if "t" in unit else ""
        return f'<span class="withheld">{plural(unit["n"], "word")}{when} · text private</span>'
    text = unit["text"]
    marked = [False] * len(text)
    for s in case["D"].get("signals", []):
        if s.get("edu") == unit["id"] and s.get("text"):
            at = text.find(s["text"])
            if at < 0:
                raise ValueError(f"{case['path']}: signal {s['id']} is not in {unit['id']}")
            marked[at:at + len(s["text"])] = [True] * len(s["text"])
    out, i = [], 0
    while i < len(text):
        j = i
        while j < len(text) and marked[j] == marked[i]:
            j += 1
        piece = escape(text[i:j], quote=False)
        out.append(f"<mark>{piece}</mark>" if marked[i] else piece)
        i = j
    return f'<samp>{"".join(out)}</samp>'


def reading(label):
    """An alternative's label, with the order codes NS and SN spelled out."""
    name, _, order = label.partition(" ")
    if name not in I.RELATIONS:
        raise ValueError(f"'{label}' is not an eRST relation")
    said = {"NS": " (nucleus first)", "SN": " (satellite first)"}
    return f"<b>{escape(name)}</b>" + said.get(order, f" {escape(order)}" if order else "")


def signal(s):
    kind = s["type"] if s["subtype"] == s["type"] else f"{s['type']}, {s['subtype'].replace('_', ' ')}"
    where = f" at {s['edu']}" if s.get("edu") else ""
    words = f': <samp>{escape(s["text"], quote=False)}</samp>' if s.get("text") else ""
    return f"<li>Signal: {kind}{where}{words}</li>"


def why(case, edge):
    """The evidence for one edge and the readings that compete with it."""
    D = case["D"]
    signals = [signal(s) for s in D.get("signals", []) if s["on"] == edge["id"]]
    notes = [f"<li>Alternative: {reading(n['alt'])} — {note(case, n['why'])}</li>"
             for n in D.get("notes", []) if n.get("on") == edge["id"]]
    notes += [f"<li>Also accepted: {reading(a)}</li>" for a in edge.get("alt", [])]
    if not signals and not notes:
        return '<p class="erst-why">No signal recorded</p>'
    label = ", ".join([plural(len(signals), "signal") if signals else "no signal"]
                      + ([plural(len(notes), "alternative")] if notes else []))
    return (f'<details class="erst-why"><summary>{label}<span class="erst-sr"> for {edge["id"]}</span>'
            f'</summary><ul>{"".join(signals + notes)}</ul></details>')


def tree(case):
    D, name = case["D"], slug(case["path"])
    built = {tuple(erst.extent(r)): r for r in D["relations"]}

    def node(span, role):
        tag = f'<span class="erst-role">{role}</span>' if role else ""
        if span not in built:
            unit = case["edus"][span[0] - 1]
            return (f'<li class="erst-edu" id="{name}-{unit["id"]}">{tag} '
                    f'<span class="erst-id">{unit["id"]}</span> {edu(case, unit)}</li>')
        r = built[span]
        parts = [tuple(c) for c in erst.children(r)]
        roles = ([f"part {i} of {len(parts)}" for i in range(1, len(parts) + 1)] if "parts" in r else
                 ["nucleus" if c == tuple(r["nucleus"]) else "satellite" for c in parts])
        inner = "".join(node(c, x) for c, x in zip(parts, roles))
        return (f'<li><details open id="{name}-{r["id"]}"><summary>{tag} <span class="erst-rel">{r["rel"]}</span> '
                f'<span class="erst-id">{r["id"]} · {span_label(case, span)}</span></summary>'
                f'{why(case, r)}<ul role="list">{inner}</ul></details></li>')

    out = [f'<div class="erst" id="{name}-tree">',
           f'<ul class="erst-tree" role="list">{node((1, len(case["edus"])), "")}</ul>']
    if D.get("secondary"):
        rows = "".join(
            f'<li id="{name}-{e["id"]}"><b>{e["rel"]}</b> <span class="erst-id">{e["id"]}</span> from '
            f'{node_link(case, e["source"])} to {node_link(case, e["target"])}{why(case, e)}</li>'
            for e in D["secondary"])
        out.append(f'<p class="erst-label">Secondary edges, outside the tree</p><ul>{rows}</ul>')
    rejected = [n for n in D.get("notes", []) if "span" in n]
    if rejected:
        rows = "".join(f'<li>{reading(n["alt"])} over {span_label(case, n["span"])} — '
                       f'{note(case, n["why"])}</li>' for n in rejected)
        out.append(f'<details><summary>{plural(len(rejected), "span")} built by one annotator and '
                   f'not kept</summary><ul>{rows}</ul></details>')
    exhibits = [u for u in case["meta"]["units"] if u.get("kind", "edu") != "edu"]
    if exhibits:
        rows = "".join(f'<li id="{name}-{u["id"]}"><span class="erst-id">{u["id"]}</span>'
                       f'<pre>{escape(u["text"], quote=False)}</pre></li>' for u in exhibits)
        out.append(f'<details><summary>{plural(len(exhibits), "exhibit")} beside the text, outside '
                   f'the tree</summary><ul>{rows}</ul></details>')
    passes = [("adjudicated", "D.json"), ("annotator a", "D.a.json"), ("annotator b", "D.b.json")]
    if not (case["path"] / "D.a.json").exists():
        passes[0] = ("one annotator", "D.json")
    out.append(f'<p class="erst-source">Records: {files(case["path"], passes)}</p></div>')
    return "\n".join(out)


def files(folder, named):
    return ", ".join(f'<a href="{SOURCE}{(folder / f).relative_to(ROOT)}">{label}</a>'
                     for label, f in named if (folder / f).exists())


# --- M: what the text makes available ----------------------------------------------------------

def item_link(case, x):
    return f'<a href="#{slug(case["U_path"].parent)}-{x}"><code>{x}</code></a>'


def weakness(U, x):
    """The status of an item too weak to count as warranted, so the table shows it."""
    status = next((i["status"] for k in ("claims", "relations") for i in U[k] if i["id"] == x), None)
    return f' <span class="grounded-weak">{status}</span>' if status and I.RANK[status] > I.RANK[I.WARRANTED] else ""


def text_map(case):
    M, name = case["M"], slug(case["path"])
    known = {x["id"] for k in ("claims", "relations", "rivals") for x in case["U"].get(k, [])}
    edges = {e["id"] for e in [*case["D"]["relations"], *case["D"].get("secondary", [])]}
    units = {u["id"] for u in case["meta"]["units"]}
    rows = []
    for m in M["map"]:
        missing = ({*m["u"]} - known) | ({m["edge"]} - edges if "edge" in m else set()) | ({*m.get("at", [])} - units)
        if missing:
            raise ValueError(f"{case['path']}/M.json: {m['id']} names {', '.join(sorted(missing))}, which do not exist")
        where = [m["edge"]] if "edge" in m else m.get("at", [])
        place = ", ".join(f'<a href="#{name}-{x}">{x}</a>' for x in where) or "nowhere"
        act = m["act"] + (", without a hedge" if m.get("hedged") is False else ", hedged" if m.get("hedged") else "")
        what = ", ".join(item_link(case, x) + weakness(case["U"], x) for x in m["u"]) or m.get("verdict", "")
        rows.append(f"<tr><td>{place}</td><td>{act}</td><td>{what}</td>"
                    f"<td>{note(case, m['note']) if m.get('note') else ''}</td></tr>")
    out = ['<div class="grounded"><div class="grounded-scroll" tabindex="0" role="region" '
           f'aria-label="What {escape(case["meta"]["title"])} conveys"><table class="grounded-map">',
           "<thead><tr><th>Where</th><th>Act</th><th>Claims and relations</th><th>Note</th></tr></thead>",
           f'<tbody>{"".join(rows)}</tbody></table></div>']
    differs = M.get("reviewer_differs") or {}
    if differs:
        # Recorded as {"first": …, "reviewer": …} or, in the held-out case, as [first, reviewer].
        pairs = {x: [d["first"], d["reviewer"]] if isinstance(d, dict) else d for x, d in differs.items()}
        rows = "".join("<li>{}: first annotator {}, reviewer {}</li>".format(
            item_link(case, x), *("no entry" if act == "-" else act for act in pair)) for x, pair in pairs.items())
        out.append(f'<details><summary>{plural(len(differs), "difference")} between the first map and '
                   f"the reviewer’s</summary><ul>{rows}</ul></details>")
    if M.get("changed"):
        rows = "".join(f"<li>{note(case, x)}</li>" for x in M["changed"])
        out.append(f"<details><summary>{plural(len(M['changed']), 'change')} made in adjudication</summary>"
                   f"<ul>{rows}</ul></details>")
    kept = [("adjudicated", "M.json"), ("first annotator", "M.a.json"), ("reviewer", "M.b.json")]
    if not (case["path"] / "M.a.json").exists():
        kept[0] = ("one annotator", "M.json")
    out.append(f'<p class="erst-source">Records: {files(case["path"], kept)}</p></div>')
    return "\n".join(out)


# --- U: the grounded graph ---------------------------------------------------------------------

ROW, COLUMN, HEIGHT, WIDTH = 40, 62, 26, 88


def layout(U):
    """Layers from premises to conclusions. Returns node positions, the route of each edge (None for
    one that returns to an earlier layer) and the size."""
    rels = U["relations"]
    out = {}
    for r in rels:
        for p in r["premises"]:
            out.setdefault(p, []).append(r["id"])
        out.setdefault(r["id"], []).append(r["conclusion"])
        out.setdefault(r["conclusion"], [])
    edges = [(a, b) for a in out for b in out[a]]
    # Reverse, for placement only, each edge that closes a cycle.
    state, back = {}, set()

    def visit(a):
        state[a] = 1
        for b in out[a]:
            if state.get(b) == 1:
                back.add((a, b))
            elif b not in state:
                visit(b)
        state[a] = 2

    for a in sorted(out, key=lambda n: (sum(b == n for _, b in edges) > 0, list(out).index(n))):
        if a not in state:
            visit(a)
    down = [(b, a) if (a, b) in back else (a, b) for a, b in edges]
    layer = dict.fromkeys(out, 0)
    for _ in out:
        for a, b in down:
            layer[b] = max(layer[b], layer[a] + 1)
    # A long edge passes through one placeholder in each layer, so it goes round the boxes.
    chains = []
    for (a, b), edge in zip(down, edges):
        if edge in back:
            continue
        chain = [a]
        for k in range(layer[a] + 1, layer[b]):
            chain.append((a, b, k))
            layer[(a, b, k)] = k
        chains.append((edge, [*chain, b]))
    columns = [[n for n in layer if layer[n] == k] for k in range(max(layer.values()) + 1)]
    near = {n: ([], []) for n in layer}
    for _, chain in chains:
        for a, b in zip(chain, chain[1:]):
            near[b][0].append(a)
            near[a][1].append(b)
    y = {n: i for col in columns for i, n in enumerate(col)}
    for sweep in range(24):
        side = sweep % 2
        for col in (columns if side == 0 else columns[::-1]):
            col.sort(key=lambda n: sum(y[m] for m in near[n][side]) / len(near[n][side]) if near[n][side] else y[n])
            y.update({n: i for i, n in enumerate(col)})
    tallest, top = max(map(len, columns)), 12 * len(back)
    at = {n: (k * (WIDTH + COLUMN) + 20, (i + (tallest - len(col)) / 2) * ROW + 7 + top)
          for k, col in enumerate(columns) for i, n in enumerate(col)}
    size = (len(columns) * (WIDTH + COLUMN) - COLUMN + 40, tallest * ROW + top)
    return at, [*chains, *((e, None) for e in sorted(back))], size


def drawing(case, U, name):
    at, routes, (width, height) = layout(U)
    items = {x["id"]: x for x in [*U["claims"], *U["relations"]]}
    relations = {r["id"] for r in U["relations"]}
    weak = {x for x in items if I.RANK[items[x]["status"]] > I.RANK[I.WARRANTED]}
    out = []
    lane = 0
    for (a, b), route in routes:
        if route is None:
            # Out of the right, over the top and into the left, so it reads like any other edge.
            lane += 1
            (x0, y0), (x1, y1), over = at[a], at[b], 12 * lane - 6
            d = f"M{x0 + WIDTH:g} {y0 + HEIGHT / 2:g}h12V{over}H{x1 - 12:g}V{y1 + HEIGHT / 2:g}H{x1:g}"
        else:
            pts = [(at[n][0], at[n][1] + HEIGHT / 2) for n in route]
            d = f"M{pts[0][0] + WIDTH:g} {pts[0][1]:g}"
            for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
                mid = (x0 + WIDTH + x1) / 2
                d += f"C{mid:g} {y0:g} {mid:g} {y1:g} {x1:g} {y1:g}"
                if i < len(pts) - 2:
                    d += f"H{x1 + WIDTH:g}"
        kind = " ".join(["return"] * (route is None) + ["weak"] * bool({a, b} & relations & weak))
        out.append(f'<path class="{kind}" data-edge="{a} {b}" d="{d}" marker-end="url(#{name}-arrow)"/>')
    for x, item in items.items():
        if x not in at:
            continue
        left, top = at[x]
        kind = "relation" if x in relations else "claim"
        said = f"{item['type']}, {item['status']}" if x in relations else item["status"]
        out.append(f'<g class="{kind}{" weak" if x in weak else ""}"><title>{escape(x)} ({said}): '
                   f'{WITHHELD if quotes(case, item["gloss"]) else escape(item["gloss"], quote=False)}</title><rect x="{left:g}" y="{top:g}" width="{WIDTH}" '
                   f'height="{HEIGHT}" rx="{13 if x in relations else 3}"/>'
                   f'<text x="{left + WIDTH / 2:g}" y="{top + 17:g}">{x}</text></g>')
    drawn = sum(x in at for x in items if x not in relations)
    label = (f"{plural(len(relations), 'relation')} joining {drawn} claims, premises on the left. "
             "The lists after the drawing give the same relations in words.")
    apart = sum(x not in at for x in items)
    caption = ("Boxes are claims and rounded labels are relations. Lines run from premises to conclusions. "
               "A dashed outline is weaker than conditional.")
    if lane:
        caption += " A heavier line over the top leads back to an earlier claim."
    if apart:
        caption += f" {plural(apart, 'claim')} in no relation {'is' if apart == 1 else 'are'} only in the list."
    return (f'<div class="grounded-scroll" tabindex="0" role="region" aria-label="Drawing of the grounded graph, {name}">'
            f'<svg role="img" aria-label="{label}" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}">'
            f'<defs><marker id="{name}-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0 0 8 4 0 8z"/></marker></defs>{"".join(out)}</svg></div>'
            f'<p class="erst-source">{caption}</p>')


def graph(folder, U, protected):
    problems = ground.validate(U)
    if problems:
        raise ValueError(f"{folder}/U.json: " + "; ".join(problems))
    name = slug(folder)
    case = {"protected": protected}

    def link(x):
        return f'<a href="#{name}-{x}"><code>{x}</code></a>'

    def item(x, body):
        status = f'<span class="status status-{x["status"]}">{x["status"]}</span>'
        extra = f' <span class="grounded-if">Condition: {note(case, x["conditions"])}.</span>' if x.get("conditions") else ""
        extra += f' <span class="grounded-if">{note(case, x["note"])}</span>' if x.get("note") else ""
        cited = f' <span class="erst-id">Evidence: {", ".join(map(link, x["evidence"]))}</span>' if x.get("evidence") else ""
        return f'<li id="{name}-{x["id"]}"><code>{x["id"]}</code> {status} {body}{extra}{cited}</li>'

    relations = "".join(
        item(r, f'{note(case, r["gloss"])}. <span class="grounded-link">{", ".join(map(link, r["premises"]))} '
                f'<b>{r["type"]}</b> {link(r["conclusion"])}</span>') for r in U["relations"])
    claims = "".join(item(c, f'<span class="grounded-kind">{escape(c["kind"])}</span> {note(case, c["gloss"])}.') for c in U["claims"])
    rivals = "".join(
        f'<li id="{name}-{v["id"]}"><code>{v["id"]}</code> {note(case, v["gloss"])}. '
        + ("Excluded by " + "; or ".join(" with ".join(map(link, g)) for g in v["excluded_by"])
           if v.get("excluded_by") else "Still live") + ".</li>" for v in U.get("rivals", []))
    evidence = "".join(
        f'<li id="{name}-{e["id"]}"><code>{e["id"]}</code> {e["kind"]}: {prose(e["source"])}'
        f' ({prose(e["anchor"])}). Supports: {prose(e["supports"])}.'
        + (f' Limits: {prose(e["limits"])}.' if e.get("limits") else "") + "</li>" for e in U.get("evidence", []))
    return "\n".join([
        f'<div class="grounded" id="{name}-graph">', drawing(case, U, name),
        f'<details open><summary>{plural(len(U["relations"]), "relation")}</summary><ul>{relations}</ul></details>',
        f'<details open><summary>{plural(len(U["claims"]), "claim")}</summary><ul>{claims}</ul></details>',
        f'<details open><summary>{plural(len(U.get("rivals", [])), "rival explanation")}</summary><ul>{rivals}</ul></details>',
        f'<details><summary>{plural(len(U.get("evidence", [])), "source")} of evidence</summary><ul>{evidence}</ul></details>',
        f'<p class="erst-source">Records: {files(folder, [("grounded graph", "U.json"), ("questions", "Q.json"), ("audience", "audience.json")])}'
        + (". The first also keeps the annotators’ gap and review notes" if U.get("gap_pass") or U.get("review_pass") else "")
        + "</p></div>",
    ])


def fragments(cases):
    """{file name: HTML} for every case that has a discourse graph."""
    out, graphs = {}, {}
    for path in sorted(p.parent for p in cases.rglob("case.json")):
        case = load(path)
        if not case["D"]:
            continue
        out[f"{slug(path)}.tree.html"] = tree(case)
        if case["U"] and case["M"]:
            out[f"{slug(path)}.map.html"] = text_map(case)
            folder = case["U_path"].parent
            # One protected text is enough to treat a graph it shares as protected.
            graphs[folder] = (case["U"], case["protected"] or graphs.get(folder, (0, False))[1])
    for folder, (U, protected) in graphs.items():
        out[f"{slug(folder)}.graph.html"] = graph(folder, U, protected)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs" / "generated"))
    out = Path(parser.parse_args().out)
    made = fragments(ROOT / "cases")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for name, html in made.items():
        (out / name).write_text(html + "\n", encoding="utf8")
    print(f"{len(made)} fragments from cases/ in {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
