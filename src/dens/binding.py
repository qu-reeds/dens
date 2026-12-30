"""Bind a map (M) to the one discourse graph (D) that its edge ids were written against.

Two annotators number their edges independently, so an edge id can exist in both graphs and name different edges.
Checking that an id exists therefore proves nothing. A binding records the graph's digest and what each referenced edge
was. It is set when a map is made and never refreshed by an edit: moving a map to another graph is `rebind`.
See docs/ARTIFACT-HANDOFF.md.
"""
import hashlib
import json

from .model import CaseError

DIGEST = "dens.graph.v1"
EDGE_KEYS = ("rel", "scene_id", "nucleus", "satellite", "parts", "source", "target",
             "nucleus_units", "satellite_units", "parts_units", "source_units", "target_units")


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def file_digest(D):
    """Digest of a case folder's graph file, notes included."""
    return _sha(D)


def edges(graph):
    graph = graph or {}
    return {e["id"]: {k: e[k] for k in EDGE_KEYS if e.get(k) is not None}
            for e in [*graph.get("relations", []), *graph.get("secondary", [])] if e.get("id")}


def graph_digest(graph):
    """Digest of a graph inside an artifact: every edge's id, label, spans and units, and every signal's place and type.

    It leaves out what redaction may change (signal text, notes, reasons) and who annotated it, so publishing a
    text-free copy keeps the binding. A graph's place in the artifact isn't part of it either.
    """
    signals = [{"id": s.get("id"), "on": s.get("on"), "type": s.get("type"), "subtype": s.get("subtype"),
                "unit_id": s.get("unit_id"), "start": (s.get("span") or {}).get("char_start"),
                "end": (s.get("span") or {}).get("char_end")} for s in graph.get("signals", [])]
    ids = [e.get("id") for e in [*graph.get("relations", []), *graph.get("secondary", [])]]
    return _sha({"digest": DIGEST, "scope": graph.get("scope", "rendering"), "edges": edges(graph), "ids": sorted(map(str, ids)),
                 "signals": sorted(signals, key=lambda s: json.dumps(s, sort_keys=True))})


def _meaning(edge):
    """What an edge joins, by unit where the units are recorded: a position can shift while the edge stays the same."""
    return {k: v for k, v in edge.items() if f"{k}_units" not in edge}


def _without_units(table, refs):
    """Referenced edges that count units by position alone, so that moving a unit would change them unseen."""
    return [x for x in refs if x in table and any(
        k in table[x] and f"{k}_units" not in table[x] for k in ("nucleus", "satellite", "parts", "source", "target"))]


def references(cmap):
    """Edge ids a map uses, in either form (`edge_id` in an artifact, `edge` in a case folder)."""
    rows = cmap.get("entries", cmap.get("map", []))
    return sorted({x for m in rows if (x := m.get("edge_id", m.get("edge"))) is not None})


def bind(cmap, graph, name):
    """A binding of this map to this graph. Every edge the map uses must be in it."""
    table = edges(graph)
    if gone := [x for x in references(cmap) if x not in table]:
        raise CaseError(f"cannot bind to {name}: it has no edge {', '.join(gone)}")
    if bare := _without_units(table, references(cmap)):
        raise CaseError(f"cannot bind to {name}: {', '.join(bare)} give positions and no unit ids")
    return {"graph": name, "digest": DIGEST, "sha256": graph_digest(graph), "edges": {x: table[x] for x in references(cmap)}}


def changed(old_edges, graph, refs):
    """Referenced edges that this graph lacks or that say something else in it."""
    table = edges(graph)
    return [x for x in refs if x not in table or x not in old_edges or _meaning(old_edges[x]) != _meaning(table[x])]


def check_changes(old_edges, graph, refs, accept=(), what="map"):
    """Refuse a move that would change what an edge id means, unless each such edge was named."""
    diff = changed(old_edges, graph, refs)
    if left := [x for x in diff if x not in set(accept)]:
        table = edges(graph)
        raise CaseError(f"{what}: these edges are not what the map was written against: " + "; ".join(
            f"{x} was {describe(old_edges.get(x))}, is {describe(table.get(x))}" for x in left)
            + ". Re-read each entry, then name the edges as accepted")
    return diff


def rebind(cmap, graph, name, accept=(), what="map"):
    """Move a bound map to another graph or revision, on purpose. Returns (binding, changed edges)."""
    old = cmap.get("graph_binding") or {}
    if not old.get("sha256"):
        raise CaseError(f"{what} is not bound, so there is nothing to check a move against. State the graph it was written against first")
    new = bind(cmap, graph, name)
    # On the same graph, an edge the binding doesn't know belongs to a new entry
    diff = [] if new["sha256"] == old["sha256"] else check_changes(old.get("edges", {}), graph, references(cmap), accept, what)
    if new["sha256"] != old["sha256"]:
        new["rebound"] = [*old.get("rebound", []), {"digest": DIGEST, "from": old["sha256"], "to": new["sha256"], "changed": diff}]
    elif old.get("rebound"):
        new["rebound"] = old["rebound"]
    return new, diff


def describe(edge):
    if not edge:
        return "absent"
    spans = [f"{k} {edge[k]}" for k in ("nucleus", "satellite", "parts", "source", "target") if k in edge]
    return f"{edge.get('rel')} ({', '.join(spans)})"


def problem(cmap, graph, name, label):
    """Why this map can't be read with this graph, or None. The digest decides, even when every id resolves."""
    b, refs = cmap.get("graph_binding"), references(cmap)
    if not b or not b.get("sha256"):
        if not refs:
            return None
        said = " and says so" if (b or {}).get("unbound") else ""
        return f"{label}: unbound{said}. It has {len(refs)} edge reference(s) and no record of the graph they were written against"
    if graph is None:
        return f"{label}: bound to {b.get('graph')} ({b['sha256']}), but there is no graph {name}"
    now = graph_digest(graph)
    if b.get("digest") != DIGEST:
        return f"{label}: binding uses digest {b.get('digest')!r}, expected {DIGEST!r}"
    if now != b["sha256"]:
        diff = changed(b.get("edges", {}), graph, refs)
        what = f"; {len(diff)} of its {len(refs)} edges differ there: {', '.join(diff[:6])}" if diff else ""
        return f"{label}: graph binding mismatch. It was written against {b['sha256']} and {name} is {now}{what}"
    table = edges(graph)
    if bare := _without_units(table, refs):
        return f"{label}: {', '.join(bare)} give positions and no unit ids, so a change to the units wouldn't show"
    if b.get("edges", {}) != {x: table.get(x) for x in refs}:
        return f"{label}: the binding's record of edges doesn't match the map's references. Entries were added or changed without binding them"
    return None


# --- Case folders ---------------------------------------------------------------------------------


def file_record(M, D, name="D.json"):
    """The `graph` record that a case folder's map carries."""
    table = edges(D)
    if gone := [x for x in references(M) if x not in table]:
        raise CaseError(f"{name} has no edge {', '.join(gone)}")
    return {"file": name, "sha256": file_digest(D), "edges": {x: table[x] for x in references(M)}}


def rebind_file(M, D, accept=(), name="D.json"):
    """`rebind` for a case folder's map. Returns (record, changed edges)."""
    old = (M.get("graph") or {})
    new = file_record(M, D, name)
    diff = [] if new["sha256"] == old["sha256"] else check_changes(old.get("edges", {}), D, references(M), accept, name)
    if new["sha256"] != old["sha256"]:
        new["rebound"] = [*old.get("rebound", []), {"digest": "file", "from": old["sha256"], "to": new["sha256"], "changed": diff}]
    elif old.get("rebound"):
        new["rebound"] = old["rebound"]
    return new, diff


def file_problem(M, D, digest=None, name="D"):
    """Why a case folder's map can't be read with this graph, or None. A map with no record can't be judged."""
    rec = (M or {}).get("graph") or {}
    if not rec.get("sha256"):
        return None
    if D is None:
        return f"graph binding: written against {rec.get('file')} ({rec['sha256']}), and there is no {name}"
    now = digest or file_digest(D)
    if now != rec["sha256"]:
        return f"graph binding mismatch: written against {rec.get('file')} ({rec['sha256']}), and {name} is {now}"
    if set(references(M)) - set(rec.get("edges", {})):
        return "graph binding: entries were added with edges it doesn't record. Run dens bind"
    return None
