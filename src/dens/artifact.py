"""Versioned, portable Explanation Project artifact (`dens.project.v1`).

Keeps three layers strictly apart:
  - discourse (D): eRST primary trees, secondary edges, signals and alternatives
  - domain (U): grounded claims, typed hypergraph relations, rivals, evidence and typed witnesses
  - reader state (K(t)/Gamma(t)): NEVER stored here; computed deterministically by `dens.semantics`

Built on top of the existing D/U/M/Q cases with lossless bidirectional migration, canonical
JSON serialization + SHA-256 content digests, partial/uncertain annotation support, fail-closed
protected-text redaction, and incremental updates with provenance tracking.
"""
from __future__ import annotations

import copy
import datetime as _dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from . import binding, erst, inventory as I, redact
from .disclose import options as goal_options
from .model import Case, CaseError, read, sha, write

SCHEMA_VERSION = "dens.project.v1"
ANALYSIS_VERSION = "dens.analysis.v1"
PRIVATE_TEXT_VERSION = "dens.private-text.v1"

RIGHTS_STATUS = {"public", "protected"}
TEXT_POLICIES = {"inline", "withheld"}
SOURCE_KINDS = {
    "git_file", "subtitle_srt", "scene_notes", "prose_file", "paper",
    "code", "witness_script", "transcript", "url", "other",
}
COMPLETENESS = {"unannotated", "machine_draft", "draft", "partial", "complete", "adjudicated"}
DOMAIN_COMPLETENESS = {"unannotated", "draft", "partial", "complete", "adjudicated"}
CORRESPONDENCE_COMPLETENESS = {"unannotated", "draft", "partial", "complete", "adjudicated"}
UNCERTAINTY = {"certain", "tentative", "ambiguous", "indeterminate", "unassessed"}
CLAIM_KINDS = {"fact", "observation", "derived", "assumption"}
EVIDENCE_KINDS = {"run", "code", "proof", "paper", "document", "broadcast", "observation", "stress", "other"}
WITNESS_KINDS = {
    "executable_check", "proof", "derivation", "empirical_source",
    "countermodel", "example_partition",
}
QUESTION_KINDS = {"what", "why", "transfer", "limit", "other"}
OBJECTIVE_KINDS = {
    "answer_question", "explain_known", "distinguish_rivals",
    "preserve_capability", "delayed_reveal", "qualify_scope", "avoid_misleading",
}
UNIT_KINDS = {"edu", "exhibit", "cue", "visual_note"}
MEDIUMS = {
    "social_post", "social_thread", "tutorial", "documentary_episode",
    "documentary_scene", "draft", "aligned_prose", "composite", "other",
}
SCENE_DEPTHS = {"full_erst", "sequence_only", "units_only", "partial"}
CROSS_LINK_KINDS = {
    "instantiation", "callback", "premise_setup", "contrast",
    "elaboration", "escalation", "reinterpretation",
}
SIGNAL_BASES = {"explicit_dm", "lexical_repetition", "thematic_callback", "visual_contrast", "unstated"}
ACTOR_KINDS = {"human", "model", "parser", "tool", "adjudicated"}
PROVENANCE_STAGES = {
    "ingest", "segment", "machine_draft", "discourse", "ground", "map",
    "review", "adjudicate", "cross_link", "migrate", "update", "redact", "hydrate",
}

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _portable_path(path: Path, base: Path | None = None) -> str:
    """Return a clean portable POSIX relative path (never embedding machine-specific /home/... prefixes)."""
    resolved = path.resolve()
    for anchor in (base.resolve() if base else None, _REPO_ROOT, Path.cwd().resolve()):
        if anchor is None:
            continue
        try:
            return resolved.relative_to(anchor).as_posix()
        except ValueError:
            continue
    return path.name


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# --- Canonical serialization & digests -----------------------------------------------------------


def canonical_dumps(obj: Any) -> str:
    """Deterministic UTF-8 JSON with sorted object keys, 2-space indent, and LF trailing newline."""
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def canonical_hash(obj: Any) -> str:
    """Content-addressable SHA-256 digest invariant under whitespace and object key order."""
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def make_stable_id(rendering_id: str, unit_id: str, content_sha: str | None = None) -> str:
    return f"{rendering_id}:{unit_id}:{content_sha[:8]}" if content_sha else f"{rendering_id}:{unit_id}"


def load_project(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    target = p / "project.json" if p.is_dir() else p
    if not target.exists():
        raise CaseError(f"project file not found: {target}")
    data = read(target)
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise CaseError(f"{target}: expected schema_version {SCHEMA_VERSION!r}, got {data.get('schema_version')!r}")
    return data


def save_project(path: str | Path, project: dict[str, Any]) -> Path:
    p = Path(path)
    target = p / "project.json" if p.is_dir() or str(path).endswith("/") else p
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(canonical_dumps(project), encoding="utf-8")
    return target


# --- Constructors & lookup helpers ---------------------------------------------------------------


def new_project(
    project_id: str,
    title: str,
    *,
    description: str = "",
    protected: bool = False,
    notice: str | None = None,
    tags: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "project": {
            "id": project_id,
            "title": title,
            "description": description,
            "rights": {
                "status": "protected" if protected else "public",
                "text_policy": "withheld" if protected else "inline",
                "notice": notice,
            },
            "tags": list(tags),
            "extensions": {},
        },
        "sources": [],
        "domain": {
            "completeness": "unannotated",
            "claims": [],
            "relations": [],
            "rivals": [],
            "evidence": [],
            "witnesses": [],
            "audit_trail": {"gap_pass": [], "review_pass": []},
            "extensions": {},
        },
        "audiences": [],
        "objectives": {
            "frozen_at": None,
            "questions": [],
            "authorial": [],
            "extensions": {},
        },
        "renderings": [],
        "provenance": [],
        "extensions": {},
    }


def new_provenance(
    prov_id: str,
    stage: str,
    *,
    actor_kind: str = "tool",
    actor_id: str = "dens",
    model: str | None = None,
    tool: str | None = "dens.artifact",
    protocol_name: str = "dens.project.v1",
    protocol_version: str = "1.0",
    blind_to: list[str] | tuple[str, ...] = (),
    inputs: list[dict[str, Any]] | None = None,
    target: dict[str, Any] | None = None,
    agreement: dict[str, Any] | None = None,
    metrics: dict[str, Any] | None = None,
    notes: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    return {
        "id": prov_id,
        "stage": stage,
        "timestamp": timestamp or utc_now(),
        "actor": {"kind": actor_kind, "id": actor_id, "model": model, "tool": tool},
        "protocol": {"name": protocol_name, "version": protocol_version, "blind_to": list(blind_to)},
        "inputs": list(inputs or []),
        "target": target or {"rendering_id": None, "scene_id": None, "layer": "project"},
        "agreement": agreement,
        "metrics": metrics,
        "notes": notes,
    }


def get_rendering(project: dict[str, Any], rendering_id: str | None = None) -> dict[str, Any]:
    renderings = project.get("renderings", [])
    if not renderings:
        raise CaseError(f"project {project.get('project', {}).get('id')!r} has no renderings")
    if rendering_id is None:
        return renderings[0]
    for r in renderings:
        if r["id"] == rendering_id:
            return r
    raise CaseError(f"unknown rendering {rendering_id!r}; available: {[r['id'] for r in renderings]}")


def get_audience(project: dict[str, Any], audience_id: str | None = None, rendering: dict[str, Any] | None = None) -> dict[str, Any]:
    audiences = project.get("audiences", [])
    wanted = audience_id or (rendering.get("default_audience_ref") if rendering else None)
    if wanted:
        for a in audiences:
            if a["id"] == wanted:
                return a
        raise CaseError(f"unknown audience {wanted!r}")
    if audiences:
        return audiences[0]
    return {"id": "default", "description": "", "claims": [], "relations": [], "extensions": {}}


def _is_protected(project: dict[str, Any], rendering: dict[str, Any] | None = None) -> bool:
    p_rights = project.get("project", {}).get("rights") or {}
    if p_rights.get("status") == "protected":
        return True
    if rendering and (rendering.get("rights") or {}).get("status") == "protected":
        return True
    sources = project.get("sources", [])
    if rendering and rendering.get("source_ref"):
        for src in sources:
            if src.get("id") == rendering["source_ref"] and src.get("rights") == "protected":
                return True
    if any(src.get("rights") == "protected" for src in sources):
        return True
    return False


def _must_withhold_text(project: dict[str, Any], rendering: dict[str, Any] | None = None) -> bool:
    """True whenever public validation must refuse inline unit/signal text."""
    if _is_protected(project, rendering):
        return True
    p_rights = project.get("project", {}).get("rights") or {}
    if p_rights.get("text_policy") == "withheld":
        return True
    if rendering and (rendering.get("rights") or {}).get("text_policy") == "withheld":
        return True
    return False


def _domain_u(project: dict[str, Any]) -> dict[str, Any]:
    """Legacy U dict view over project['domain']."""
    dom = project.get("domain", {})
    out: dict[str, Any] = {
        "claims": [
            {k: v for k, v in {
                "id": c["id"],
                "gloss": c["gloss"],
                "kind": c.get("kind", "fact"),
                "status": c["status"],
                "evidence": list(c.get("evidence", [])),
                "conditions": c.get("conditions"),
                "note": c.get("note"),
            }.items() if v is not None}
            for c in dom.get("claims", [])
        ],
        "relations": [
            {k: v for k, v in {
                "id": r["id"],
                "type": r["type"],
                "premises": list(r["premises"]),
                "conclusion": r["conclusion"],
                "status": r["status"],
                "gloss": r.get("gloss"),
                "conditions": r.get("conditions"),
                "evidence": list(r.get("evidence", [])),
                "note": r.get("note"),
            }.items() if v is not None}
            for r in dom.get("relations", [])
        ],
        "rivals": [
            {k: v for k, v in {
                "id": v_item["id"],
                "gloss": v_item["gloss"],
                "excluded_by": [list(g) for g in v_item.get("excluded_by", [])],
                "note": v_item.get("note"),
            }.items() if v is not None}
            for v_item in dom.get("rivals", [])
        ],
        "evidence": [
            {k: v for k, v in {
                "id": e["id"],
                "kind": e.get("kind", "document"),
                "source": e.get("source"),
                "anchor": e.get("anchor"),
                "supports": e.get("supports"),
                "limits": e.get("limits"),
            }.items() if v is not None}
            for e in dom.get("evidence", [])
        ],
    }
    audit_trail = dom.get("audit_trail") or {}
    if audit_trail.get("gap_pass"):
        out["gap_pass"] = list(audit_trail["gap_pass"])
    if audit_trail.get("review_pass"):
        out["review_pass"] = list(audit_trail["review_pass"])
    return out


def _discourse_to_legacy(
    graph: dict[str, Any] | None,
    *,
    scene_id: str | None = None,
    edu_ordinal_by_id: dict[str, int] | None = None,
) -> dict[str, Any] | None:
    if not graph:
        return None

    def _remap(unit_list: list[str] | None, fallback: Any) -> list[int]:
        if edu_ordinal_by_id is not None and unit_list:
            ords = [edu_ordinal_by_id[uid] for uid in unit_list if uid in edu_ordinal_by_id]
            if ords:
                return [min(ords), max(ords)]
        return list(fallback) if isinstance(fallback, (list, tuple)) else []

    rels = []
    for r in graph.get("relations", []):
        if scene_id is not None and r.get("scene_id") != scene_id:
            continue
        item: dict[str, Any] = {"id": r.get("id", "?"), "rel": r.get("rel")}
        if "parts" in r and r["parts"] is not None:
            p_units = r.get("parts_units") or [None] * len(r["parts"])
            item["parts"] = [_remap(u_list, p) for u_list, p in zip(p_units, r["parts"])]
        else:
            item["nucleus"] = _remap(r.get("nucleus_units"), r.get("nucleus"))
            item["satellite"] = _remap(r.get("satellite_units"), r.get("satellite"))
        rels.append(item)
    secs = []
    for e in graph.get("secondary", []):
        if scene_id is not None and e.get("scene_id") != scene_id:
            continue
        secs.append({
            "id": e.get("id", "?"),
            "rel": e.get("rel"),
            "source": _remap(e.get("source_units"), e.get("source")),
            "target": _remap(e.get("target_units"), e.get("target")),
        })
    valid_edge_ids = {r["id"] for r in rels} | {e["id"] for e in secs}
    sigs = []
    for s in graph.get("signals", []):
        if scene_id is not None and s.get("on") not in valid_edge_ids:
            continue
        sig: dict[str, Any] = {
            "id": s.get("id", "?"),
            "on": s.get("on"),
            "type": s.get("type"),
            "subtype": s.get("subtype"),
            "edu": s.get("unit_id"),
        }
        sp = s.get("span") or {}
        if sp.get("char_start") is not None and sp.get("char_end") is not None:
            sig["start"] = sp["char_start"]
            sig["end"] = sp["char_end"]
        if "text" in s and s["text"] is not None:
            sig["text"] = s["text"]
        sigs.append(sig)
    out: dict[str, Any] = {"relations": rels, "secondary": secs, "signals": sigs}
    notes = [
        n for n in graph.get("notes", [])
        if scene_id is None or n.get("on") in valid_edge_ids
    ]
    if notes:
        out["notes"] = copy.deepcopy(notes)
    return out


def _correspondence_to_legacy(cmap: dict[str, Any] | None) -> dict[str, Any] | None:
    if not cmap:
        return None
    entries = []
    for m in cmap.get("entries", []):
        item: dict[str, Any] = {"id": m["id"], "act": m["act"]}
        if m.get("edge_id") is not None:
            item["edge"] = m["edge_id"]
        elif m.get("unit_ids"):
            item["at"] = list(m["unit_ids"])
        item["u"] = list(m.get("u_refs", []))
        if m.get("hedged") is not None:
            item["hedged"] = m["hedged"]
        if m.get("presents") is not None:
            item["presents"] = list(m["presents"])
        if m.get("verdict") is not None:
            item["verdict"] = m["verdict"]
        if m.get("note") is not None:
            item["note"] = m["note"]
        entries.append(item)
    out: dict[str, Any] = {}
    if cmap.get("annotator"):
        out["annotator"] = cmap["annotator"]
    out["map"] = entries
    if cmap.get("reviewer_differs"):
        out["reviewer_differs"] = copy.deepcopy(cmap["reviewer_differs"])
    # Restore any lossless legacy top-level extras (e.g. `changed`, `review`)
    for k, v in (cmap.get("legacy_extra") or {}).items():
        out[k] = copy.deepcopy(v)
    return out


def _unit_to_legacy(u: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"id": u["id"], "kind": u.get("kind", "edu")}
    tc = u.get("timecode") or {}
    if tc.get("t_start") is not None:
        out["t"] = tc["t_start"]
    if tc.get("t_end") is not None:
        out["t1"] = tc["t_end"]
    out["n"] = u.get("word_count", 0)
    if u.get("sha256") is not None:
        out["sha256"] = u["sha256"]
    if "text" in u and u["text"] is not None:
        out["text"] = u["text"]
    return out


def resolve_schedule(rendering: dict[str, Any], schedule: str | None = None) -> tuple[list[str], bool]:
    """Return `(order_unit_ids, is_custom_order)` for a rendering and optional schedule name.

    `is_custom_order` is True whenever the active schedule differs from canonical unit order
    (either a named custom schedule or a reordered/abridged `disclosure.order`).
    """
    canonical = [u["id"] for u in rendering.get("units", [])]
    disc_cfg = rendering.get("disclosure") or {}
    if schedule and schedule != "order":
        custom = disc_cfg.get("custom_schedules") or {}
        if schedule not in custom:
            raise CaseError(f"rendering {rendering['id']!r}: unknown schedule {schedule!r}")
        order_ids = list(custom[schedule])
    else:
        order_ids = list(disc_cfg.get("order") or canonical)
    return order_ids, (order_ids != canonical)


def graphs_of(rendering: dict[str, Any]) -> dict[str, Any]:
    """Every discourse graph of a rendering by the name a map's binding uses: `primary`, or a draft's key."""
    disc = rendering.get("discourse") or {}
    out = {k: g for k, g in (disc.get("drafts") or {}).items() if g}
    if disc.get("primary"):
        out["primary"] = disc["primary"]
    return out


def select_layers(
    rendering: dict[str, Any], annotator: str | None = None, map_annotator: str | None = None
) -> tuple[str, dict[str, Any] | None, str, dict[str, Any] | None]:
    """The graph and map an analysis reads, as `(graph name, graph, map name, map)`. Refuses a pair that isn't bound.

    `annotator` picks a draft graph, and that annotator's map if there is one. `map_annotator` picks a draft map
    alone, which leaves it on the primary graph. The binding then decides whether the pair may be read together.
    """
    rid = rendering.get("id", "?")
    gname = annotator or "primary"
    graphs = graphs_of(rendering)
    if annotator and annotator not in graphs:
        raise CaseError(f"rendering {rid!r}: no discourse draft {annotator!r}; available: {sorted(set(graphs) - {'primary'})}")
    corr = rendering.get("correspondence") or {}
    drafts = corr.get("drafts") or {}
    if map_annotator and not drafts.get(map_annotator):
        raise CaseError(f"rendering {rid!r}: no map draft {map_annotator!r}; available: {sorted(drafts)}")
    mname = map_annotator or (annotator if annotator and drafts.get(annotator) else "primary")
    cmap = corr.get("primary") if mname == "primary" else drafts[mname]
    graph = graphs.get(gname)
    if cmap:
        layer = "M.primary" if mname == "primary" else f"M.drafts.{mname}"
        if bad := binding.problem(cmap, graph, f"D.{gname}", f"rendering {rid}/{layer}"):
            raise CaseError(bad)
    return gname, graph, mname, cmap


# --- In-memory bridge to legacy Case -------------------------------------------------------------


def to_case(
    project: dict[str, Any],
    rendering_id: str | None = None,
    *,
    annotator: str | None = None,
    map_annotator: str | None = None,
    audience_id: str | None = None,
    schedule: str | None = None,
) -> Case:
    """Project a rendering into an in-memory `dens.model.Case` so existing analyses run directly.

    `c.units` and `c.D` remain in the rendering's canonical order so eRST primary trees stay
    projective. Custom disclosure orders are passed via `order=` to `disclose.timeline`; when a
    schedule is abridged (omits some units), `c.M` is filtered to entries whose required units are
    present in the schedule so evaluation never crashes on omitted units.
    """
    rendering = get_rendering(project, rendering_id)
    audience = get_audience(project, audience_id, rendering)

    canonical_units = [_unit_to_legacy(u) for u in rendering.get("units", [])]
    order_ids, _ = resolve_schedule(rendering, schedule)
    active_unit_set = set(order_ids)

    _, graph, _, cmap = select_layers(rendering, annotator, map_annotator)

    dom = project.get("domain") or {}
    has_u = bool(dom.get("claims") or dom.get("relations"))
    objs = project.get("objectives") or {}
    qs = objs.get("questions") or []
    disc_cfg = rendering.get("disclosure") or {}

    c = object.__new__(Case)
    c.path = Path(".")
    c.id = rendering.get("legacy_case_id") or rendering["id"]
    c.meta = {
        "id": c.id,
        "title": rendering.get("title", rendering["id"]),
        "situation": rendering.get("situation", ""),
        "units": canonical_units,
    }
    if _is_protected(project, rendering):
        c.meta["rights"] = (project["project"]["rights"].get("notice") or "protected: text only in the private corpus")
    c.units = canonical_units
    c.audience = {
        "id": audience.get("id", "default"),
        "description": audience.get("description", ""),
        "claims": list(audience.get("claims", [])),
        "relations": list(audience.get("relations", [])),
    }
    canonical_edus = [x for x in canonical_units if x.get("kind", "edu") == "edu"]
    edu_ord_by_id = {u["id"]: idx for idx, u in enumerate(canonical_edus, 1)}
    if graph:
        use_map = edu_ord_by_id if graph.get("scope", "rendering") == "per_scene" else None
        c.D = _discourse_to_legacy(graph, edu_ordinal_by_id=use_map)
    else:
        c.D = None
    c.U = _domain_u(project) if has_u else None
    c.M = _correspondence_to_legacy(cmap)
    # If the active schedule is abridged (omits some units), drop correspondence entries requiring omitted units
    if c.M is not None and active_unit_set < {u["id"] for u in canonical_units}:
        edge_map = {e["id"]: e for e in [*(c.D or {}).get("relations", []), *(c.D or {}).get("secondary", [])]}
        kept = []
        for entry in c.M["map"]:
            if entry["act"] == "omits":
                kept.append(entry)
            elif "edge" in entry and entry["edge"] in edge_map:
                e = edge_map[entry["edge"]]
                a, b = erst.extent(e) if ("parts" in e or "nucleus" in e) else (
                    min(e["source"][0], e["target"][0]), max(e["source"][1], e["target"][1])
                )
                req = {u["id"] for u in canonical_edus[a - 1:b]}
                if req <= active_unit_set:
                    kept.append(entry)
            elif entry.get("at"):
                if set(entry["at"]) <= active_unit_set:
                    kept.append(entry)
        c.M["map"] = kept
    c.Q = {"questions": copy.deepcopy(qs), **({"frozen": objs["frozen_at"]} if objs.get("frozen_at") else {})} if qs else None
    c.acts = I.STRICT if disc_cfg.get("policy") == "strict" else None
    c._index()
    return c


# --- Deterministic Validation --------------------------------------------------------------------


def _span_units(edus: list[dict[str, Any]], span: list[int]) -> list[str]:
    a, b = span
    return [u["id"] for u in edus[a - 1:b]]


def _validate_discourse_graph(
    graph: dict[str, Any],
    rendering: dict[str, Any],
    *,
    label: str,
    protected: bool,
    allow_private_text: bool,
    allow_partial: bool,
) -> list[str]:
    bad: list[str] = []
    units = rendering.get("units", [])
    unit_by_id = {u["id"]: u for u in units if u.get("id")}
    all_edus = [u for u in units if u.get("id") and u.get("kind", "edu") == "edu"]
    scope = graph.get("scope", "rendering")
    if scope not in ("rendering", "per_scene"):
        bad.append(f"{label}: invalid scope {scope!r}")
        return bad

    rels = graph.get("relations", [])
    secs = graph.get("secondary", [])
    sigs = graph.get("signals", [])

    # Protected text fail-closed check on signals
    if protected and not allow_private_text:
        for s in sigs:
            if s.get("text") is not None:
                bad.append(f"{label}: signal {s.get('id')} contains protected text in a withheld artifact")

    # Group by scene when scope == "per_scene"
    scenes_by_id = {sc["id"]: sc for sc in rendering.get("scenes", []) if sc.get("id")}
    groups: list[tuple[str | None, list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]] = []
    if scope == "per_scene":
        scene_ids = sorted({r.get("scene_id") for r in rels} | {e.get("scene_id") for e in secs}, key=lambda x: str(x))
        for sid in scene_ids:
            if sid not in scenes_by_id:
                bad.append(f"{label}: unknown scene_id {sid!r} in per_scene discourse graph")
                continue
            sc_units = [unit_by_id[uid] for uid in scenes_by_id[sid].get("unit_ids", []) if uid in unit_by_id]
            sc_edus = [u for u in sc_units if u.get("kind", "edu") == "edu"]
            sc_rels = [r for r in rels if r.get("scene_id") == sid]
            sc_secs = [e for e in secs if e.get("scene_id") == sid]
            groups.append((sid, sc_edus, sc_rels, sc_secs))
    else:
        groups.append((None, all_edus, rels, secs))

    edge_ids: set[str] = set()
    for sid, edus, g_rels, g_secs in groups:
        prefix = f"{label}[{sid}]" if sid else label
        n = len(edus)
        g_ids = {r.get("id") for r in g_rels if r.get("id")} | {e.get("id") for e in g_secs if e.get("id")}
        g_sigs = [s for s in sigs if s.get("on") in g_ids]

        # Pre-check structural keys on relations & secondary edges before invoking erst.check
        struct_bad = False
        for r in g_rels:
            rid = r.get("id", "?")
            if "parts" in r and r["parts"] is not None:
                if not isinstance(r["parts"], list) or any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in r["parts"]):
                    bad.append(f"{prefix}/{rid}: malformed parts span")
                    struct_bad = True
            else:
                for key in ("nucleus", "satellite"):
                    sp = r.get(key)
                    if not isinstance(sp, (list, tuple)) or len(sp) != 2:
                        bad.append(f"{prefix}/{rid}: missing or malformed {key} span")
                        struct_bad = True
        for e in g_secs:
            eid = e.get("id", "?")
            for key in ("source", "target"):
                sp = e.get(key)
                if not isinstance(sp, (list, tuple)) or len(sp) != 2:
                    bad.append(f"{prefix}/{eid}: missing or malformed {key} span")
                    struct_bad = True

        # Run eRST structural check only when spans are well-typed 2-tuples
        if not struct_bad and (g_rels or g_secs):
            legacy_d = _discourse_to_legacy(
                {"relations": g_rels, "secondary": g_secs, "signals": g_sigs},
                scene_id=None,
            )
            if legacy_d:
                errs = erst.check(legacy_d, n)
                if allow_partial:
                    # Partial / machine drafts may omit root attachment across unannotated stretches
                    errs = [
                        e for e in errs
                        if "whole text" not in e and "not attached to the tree" not in e
                    ]
                bad.extend(f"{prefix}: {e}" for e in errs)

        # Check unit-ID <-> ordinal alignment and uncertainty/alternatives
        for r in g_rels:
            rid = r.get("id", "?")
            if rid in edge_ids:
                bad.append(f"{prefix}: duplicate relation id {rid!r}")
            edge_ids.add(rid)
            if r.get("uncertainty", "certain") not in UNCERTAINTY:
                bad.append(f"{prefix}/{rid}: unknown uncertainty {r.get('uncertainty')!r}")
            if not struct_bad:
                if "parts" in r and r["parts"] is not None:
                    if r.get("parts_units") is not None:
                        expected = [_span_units(edus, p) for p in r["parts"]]
                        if r["parts_units"] != expected:
                            bad.append(f"{prefix}/{rid}: parts_units does not match parts ordinal span")
                else:
                    if r.get("nucleus_units") is not None and r.get("nucleus") is not None:
                        if r["nucleus_units"] != _span_units(edus, r["nucleus"]):
                            bad.append(f"{prefix}/{rid}: nucleus_units does not match nucleus ordinal span")
                    if r.get("satellite_units") is not None and r.get("satellite") is not None:
                        if r["satellite_units"] != _span_units(edus, r["satellite"]):
                            bad.append(f"{prefix}/{rid}: satellite_units does not match satellite ordinal span")
        for e in g_secs:
            eid = e.get("id", "?")
            if eid in edge_ids:
                bad.append(f"{prefix}: duplicate secondary edge id {eid!r}")
            edge_ids.add(eid)
            if e.get("uncertainty", "certain") not in UNCERTAINTY:
                bad.append(f"{prefix}/{eid}: unknown uncertainty {e.get('uncertainty')!r}")
            if not struct_bad:
                if e.get("source_units") is not None and e.get("source") is not None:
                    if e["source_units"] != _span_units(edus, e["source"]):
                        bad.append(f"{prefix}/{eid}: source_units does not match source ordinal span")
                if e.get("target_units") is not None and e.get("target") is not None:
                    if e["target_units"] != _span_units(edus, e["target"]):
                        bad.append(f"{prefix}/{eid}: target_units does not match target ordinal span")

    # Validate signals across the graph
    sig_ids: set[str] = set()
    for s in sigs:
        sid = s.get("id", "?")
        if sid in sig_ids:
            bad.append(f"{label}: duplicate signal id {sid!r}")
        sig_ids.add(sid)
        if s.get("on") not in edge_ids:
            bad.append(f"{label}/signal {sid}: edge {s.get('on')!r} does not exist")
        if s.get("type") not in I.SIGNALS or s.get("subtype") not in I.SIGNALS.get(s.get("type", ""), set()):
            bad.append(f"{label}/signal {sid}: unknown signal type {s.get('type')}/{s.get('subtype')}")
        uid = s.get("unit_id")
        if uid is not None and uid not in unit_by_id:
            bad.append(f"{label}/signal {sid}: unknown unit_id {uid!r}")
        elif uid is not None and s.get("text") is not None and unit_by_id[uid].get("text") is not None:
            utext = unit_by_id[uid]["text"]
            stext = s["text"]
            sp = s.get("span") or {}
            if sp.get("char_start") is not None and sp.get("char_end") is not None:
                a, b = sp["char_start"], sp["char_end"]
                if not (0 <= a <= b <= len(utext)) or utext[a:b] != stext:
                    bad.append(f"{label}/signal {sid}: span [{a}, {b}] does not match text {stext!r} in {uid}")
            elif stext not in utext:
                bad.append(f"{label}/signal {sid}: text {stext!r} not found in {uid}")
    return bad


def validate_project(
    project: dict[str, Any],
    *,
    strict: bool = False,
    allow_private_text: bool = False,
) -> list[str]:
    """Deterministically validate a `dens.project.v1` artifact. Returns list of violations (empty = valid)."""
    bad: list[str] = []
    if not isinstance(project, dict):
        return ["root must be a JSON object"]
    if project.get("schema_version") != SCHEMA_VERSION:
        bad.append(f"schema_version must be {SCHEMA_VERSION!r}, got {project.get('schema_version')!r}")

    meta = project.get("project")
    if not isinstance(meta, dict):
        bad.append("missing 'project' metadata object")
        return bad
    if not meta.get("id"):
        bad.append("project.id is required")
    if not meta.get("title"):
        bad.append("project.title is required")
    rights = meta.get("rights") or {}
    if rights.get("status") not in RIGHTS_STATUS:
        bad.append(f"project.rights.status invalid: {rights.get('status')!r}")
    if rights.get("text_policy") not in TEXT_POLICIES:
        bad.append(f"project.rights.text_policy invalid: {rights.get('text_policy')!r}")
    if (_is_protected(project) or rights.get("status") == "protected") and rights.get("text_policy") != "withheld" and not allow_private_text:
        bad.append("protected project or protected source must set text_policy='withheld' in public artifacts")
    if not isinstance(project.get("extensions", {}), dict):
        bad.append("project-level extensions must be an object")

    # Sources
    source_ids: set[str] = set()
    for src in project.get("sources", []):
        sid = src.get("id")
        if not sid:
            bad.append("source entry missing id")
            continue
        if sid in source_ids:
            bad.append(f"duplicate source id {sid!r}")
        source_ids.add(sid)
        if src.get("kind") not in SOURCE_KINDS:
            bad.append(f"source {sid}: unknown kind {src.get('kind')!r}")
        if src.get("rights") not in RIGHTS_STATUS:
            bad.append(f"source {sid}: unknown rights {src.get('rights')!r}")
        if src.get("sha256") is not None and not _SHA256_RE.match(str(src["sha256"])):
            bad.append(f"source {sid}: invalid sha256 {src['sha256']!r}")

    # Provenance
    prov_ids: set[str] = set()
    for pv in project.get("provenance", []):
        pid = pv.get("id")
        if not pid:
            bad.append("provenance entry missing id")
            continue
        if pid in prov_ids:
            bad.append(f"duplicate provenance id {pid!r}")
        prov_ids.add(pid)
        if pv.get("stage") not in PROVENANCE_STAGES:
            bad.append(f"provenance {pid}: unknown stage {pv.get('stage')!r}")
        actor = pv.get("actor") or {}
        if actor.get("kind") not in ACTOR_KINDS:
            bad.append(f"provenance {pid}: unknown actor.kind {actor.get('kind')!r}")

    # Domain (U + typed witnesses)
    dom = project.get("domain") or {}
    dom_comp = dom.get("completeness", "unannotated")
    if dom_comp not in DOMAIN_COMPLETENESS:
        bad.append(f"domain.completeness invalid: {dom_comp!r}")
    claims = dom.get("claims", [])
    relations = dom.get("relations", [])
    rivals = dom.get("rivals", [])
    evidence = dom.get("evidence", [])
    witnesses = dom.get("witnesses", [])

    all_dom_ids = [x.get("id") for grp in (claims, relations, rivals, evidence, witnesses) for x in grp]
    seen_dom: set[str] = set()
    for i in all_dom_ids:
        if not i:
            bad.append("domain entry missing id")
        elif i in seen_dom:
            bad.append(f"domain: duplicate id {i!r}")
        else:
            seen_dom.add(i)

    claim_by_id = {c["id"]: c for c in claims if c.get("id")}
    rel_by_id = {r["id"]: r for r in relations if r.get("id")}
    rival_by_id = {v["id"]: v for v in rivals if v.get("id")}
    ev_ids = {e["id"] for e in evidence if e.get("id")}
    wit_ids = {w["id"] for w in witnesses if w.get("id")}
    u_known = set(claim_by_id) | set(rel_by_id)

    for e in evidence:
        eid = e.get("id", "?")
        if e.get("kind", "document") not in EVIDENCE_KINDS:
            bad.append(f"evidence {eid}: unknown kind {e.get('kind')!r}")
        if e.get("source_ref") is not None and e["source_ref"] not in source_ids:
            bad.append(f"evidence {eid}: unknown source_ref {e['source_ref']!r}")

    for c in claims:
        cid = c.get("id", "?")
        if not c.get("gloss"):
            bad.append(f"claim {cid}: missing gloss")
        if c.get("kind", "fact") not in CLAIM_KINDS:
            bad.append(f"claim {cid}: unknown kind {c.get('kind')!r}")
        if c.get("status") not in I.STATUS:
            bad.append(f"claim {cid}: unknown status {c.get('status')!r}")
        if c.get("uncertainty", "certain") not in UNCERTAINTY:
            bad.append(f"claim {cid}: unknown uncertainty {c.get('uncertainty')!r}")
        if (strict or dom_comp not in ("unannotated", "draft")) and c.get("status") in I.NEEDS_EVIDENCE and not c.get("evidence"):
            bad.append(f"claim {cid}: recorded as {c['status']} without evidence")
        for eid in c.get("evidence", []):
            if eid not in ev_ids:
                bad.append(f"claim {cid}: evidence {eid!r} does not exist")
        for wid in c.get("witnesses", []):
            if wid not in wit_ids:
                bad.append(f"claim {cid}: witness {wid!r} does not exist")
        for pid in c.get("provenance_refs", []):
            if pid not in prov_ids:
                bad.append(f"claim {cid}: provenance_ref {pid!r} does not exist")

    for r in relations:
        rid = r.get("id", "?")
        rtype = r.get("type")
        if rtype in I.RELATIONS:
            bad.append(f"relation {rid}: eRST label {rtype!r} is forbidden in domain U")
        elif rtype not in I.U_TYPES:
            bad.append(f"relation {rid}: unknown U type {rtype!r}")
        if r.get("status") not in I.STATUS:
            bad.append(f"relation {rid}: unknown status {r.get('status')!r}")
        if r.get("uncertainty", "certain") not in UNCERTAINTY:
            bad.append(f"relation {rid}: unknown uncertainty {r.get('uncertainty')!r}")
        if not r.get("premises"):
            bad.append(f"relation {rid}: no premises")
        for p in [*r.get("premises", []), r.get("conclusion")]:
            if p not in claim_by_id:
                bad.append(f"relation {rid}: {p!r} is not a claim")
        if r.get("status") == "conditional" and not r.get("conditions"):
            bad.append(f"relation {rid}: conditional, but no conditions stated")
        if (strict or dom_comp not in ("unannotated", "draft")) and r.get("status") in I.NEEDS_EVIDENCE and not r.get("evidence"):
            bad.append(f"relation {rid}: recorded as {r['status']} without evidence")
        for eid in r.get("evidence", []):
            if eid not in ev_ids:
                bad.append(f"relation {rid}: evidence {eid!r} does not exist")
        for wid in r.get("witnesses", []):
            if wid not in wit_ids:
                bad.append(f"relation {rid}: witness {wid!r} does not exist")
        for pid in r.get("provenance_refs", []):
            if pid not in prov_ids:
                bad.append(f"relation {rid}: provenance_ref {pid!r} does not exist")

    for v in rivals:
        vid = v.get("id", "?")
        for group in v.get("excluded_by", []):
            for cid in group:
                if cid not in claim_by_id:
                    bad.append(f"rival {vid}: {cid!r} is not a claim")

    for w in witnesses:
        wid = w.get("id", "?")
        if w.get("kind") not in WITNESS_KINDS:
            bad.append(f"witness {wid}: unknown kind {w.get('kind')!r}")
        if w.get("status") not in I.STATUS:
            bad.append(f"witness {wid}: unknown status {w.get('status')!r}")
        if w.get("source_ref") is not None and w["source_ref"] not in source_ids:
            bad.append(f"witness {wid}: unknown source_ref {w['source_ref']!r}")
        for eid in w.get("evidence", []):
            if eid not in ev_ids:
                bad.append(f"witness {wid}: evidence {eid!r} does not exist")
        for uref in [*w.get("supports_u", []), *w.get("refutes_u", [])]:
            if uref not in u_known:
                bad.append(f"witness {wid}: unknown U ref {uref!r}")
        for chk, val in (w.get("checks") or {}).items():
            if not isinstance(val, bool):
                bad.append(f"witness {wid}: check {chk!r} must be bool")

    # Audiences
    aud_ids: set[str] = set()
    for a in project.get("audiences", []):
        aid = a.get("id")
        if not aid:
            bad.append("audience entry missing id")
            continue
        if aid in aud_ids:
            bad.append(f"duplicate audience id {aid!r}")
        aud_ids.add(aid)
        if u_known:
            for x in a.get("claims", []):
                if x not in claim_by_id:
                    bad.append(f"audience {aid}: claim {x!r} not in domain")
            for x in a.get("relations", []):
                if x not in rel_by_id:
                    bad.append(f"audience {aid}: relation {x!r} not in domain")

    # Objectives (Q + authorial)
    objs = project.get("objectives") or {}
    q_ids: set[str] = set()
    for q in objs.get("questions", []):
        qid = q.get("id")
        if not qid:
            bad.append("question missing id")
            continue
        if qid in q_ids:
            bad.append(f"duplicate question id {qid!r}")
        q_ids.add(qid)
        if q.get("kind", "what") not in QUESTION_KINDS:
            bad.append(f"question {qid}: unknown kind {q.get('kind')!r}")
        if q.get("audience_ref") is not None and q["audience_ref"] not in aud_ids:
            bad.append(f"question {qid}: unknown audience_ref {q['audience_ref']!r}")
        for x in goal_options(q.get("goal", [])):
            if x not in u_known:
                bad.append(f"question {qid}: goal {x!r} not in domain")
        for x in q.get("wrong", []):
            if x not in u_known:
                bad.append(f"question {qid}: wrong {x!r} not in domain")
            else:
                st = (claim_by_id.get(x) or rel_by_id[x]).get("status")
                if st not in I.RANK or I.RANK[st] < I.RANK["unsupported"]:
                    bad.append(f"question {qid}: wrong element {x!r} must be unsupported or contradicted in domain")

    ao_ids: set[str] = set()
    for obj in objs.get("authorial", []):
        oid = obj.get("id")
        if not oid:
            bad.append("authorial objective missing id")
            continue
        if oid in ao_ids:
            bad.append(f"duplicate authorial objective id {oid!r}")
        ao_ids.add(oid)
        if obj.get("kind") not in OBJECTIVE_KINDS:
            bad.append(f"objective {oid}: unknown kind {obj.get('kind')!r}")
        if obj.get("mode", "charitable") not in ("charitable", "strict"):
            bad.append(f"objective {oid}: unknown mode {obj.get('mode')!r}")
        if obj.get("priority", "required") not in ("required", "preferred"):
            bad.append(f"objective {oid}: unknown priority {obj.get('priority')!r}")
        if obj.get("audience_ref") is not None and obj["audience_ref"] not in aud_ids:
            bad.append(f"objective {oid}: unknown audience_ref {obj['audience_ref']!r}")
        tg = obj.get("targets") or {}
        for qref in tg.get("questions", []):
            if qref not in q_ids:
                bad.append(f"objective {oid}: unknown question target {qref!r}")
        for cref in tg.get("claims", []):
            if cref not in claim_by_id:
                bad.append(f"objective {oid}: unknown claim target {cref!r}")
        for rref in tg.get("relations", []):
            if rref not in rel_by_id:
                bad.append(f"objective {oid}: unknown relation target {rref!r}")
        for vref in tg.get("rivals", []):
            if vref not in rival_by_id:
                bad.append(f"objective {oid}: unknown rival target {vref!r}")
        for fref in tg.get("forbid", []):
            if fref not in u_known:
                bad.append(f"objective {oid}: unknown forbid target {fref!r}")

    # Renderings
    rend_ids = [r.get("id") for r in project.get("renderings", [])]
    seen_r: set[str] = set()
    for rid in rend_ids:
        if not rid:
            bad.append("rendering missing id")
        elif rid in seen_r:
            bad.append(f"duplicate rendering id {rid!r}")
        else:
            seen_r.add(rid)

    for rend in project.get("renderings", []):
        rid = rend.get("id", "?")
        withhold = _must_withhold_text(project, rend)
        if rend.get("medium", "other") not in MEDIUMS:
            bad.append(f"rendering {rid}: unknown medium {rend.get('medium')!r}")
        if rend.get("source_ref") is not None and rend["source_ref"] not in source_ids:
            bad.append(f"rendering {rid}: unknown source_ref {rend['source_ref']!r}")
        if rend.get("default_audience_ref") is not None and rend["default_audience_ref"] not in aud_ids:
            bad.append(f"rendering {rid}: unknown default_audience_ref {rend['default_audience_ref']!r}")
        if rend.get("parent_rendering_id") is not None and rend["parent_rendering_id"] not in seen_r:
            bad.append(f"rendering {rid}: unknown parent_rendering_id {rend['parent_rendering_id']!r}")

        # Units
        unit_ids: set[str] = set()
        stable_ids: set[str] = set()
        edu_ord = 0
        last_t: float | None = None
        for u in rend.get("units", []):
            uid = u.get("id")
            if not uid:
                bad.append(f"rendering {rid}: unit missing id")
                continue
            if uid in unit_ids:
                bad.append(f"rendering {rid}: duplicate unit id {uid!r}")
            unit_ids.add(uid)
            sid = u.get("stable_id")
            if not sid:
                bad.append(f"rendering {rid}/{uid}: missing stable_id")
            elif sid in stable_ids:
                bad.append(f"rendering {rid}/{uid}: duplicate stable_id {sid!r}")
            else:
                stable_ids.add(sid)
            if u.get("kind", "edu") not in UNIT_KINDS:
                bad.append(f"rendering {rid}/{uid}: unknown unit kind {u.get('kind')!r}")
            if u.get("kind", "edu") == "edu":
                edu_ord += 1
                if u.get("ordinal") is not None and u["ordinal"] != edu_ord:
                    bad.append(f"rendering {rid}/{uid}: ordinal {u['ordinal']} != expected {edu_ord}")
            if withhold and not allow_private_text and u.get("text") is not None:
                label = "protected" if _is_protected(project, rend) else "withheld"
                bad.append(f"rendering {rid}/{uid}: {label} unit contains inline text")
            if u.get("text") is not None and u.get("sha256") is not None:
                if sha(u["text"]) != u["sha256"]:
                    bad.append(f"rendering {rid}/{uid}: text sha256 mismatch")
            if u.get("word_count", 0) < 0:
                bad.append(f"rendering {rid}/{uid}: negative word_count")
            sp = u.get("span") or {}
            if sp.get("char_start") is not None and sp.get("char_end") is not None and sp["char_start"] > sp["char_end"]:
                bad.append(f"rendering {rid}/{uid}: char_start > char_end")
            if sp.get("cue_start") is not None and sp.get("cue_end") is not None and sp["cue_start"] > sp["cue_end"]:
                bad.append(f"rendering {rid}/{uid}: cue_start > cue_end")
            tc = u.get("timecode") or {}
            t0, t1 = tc.get("t_start"), tc.get("t_end")
            if t0 is not None and t1 is not None and t0 > t1:
                bad.append(f"rendering {rid}/{uid}: t_start > t_end")
            if t0 is not None:
                if last_t is not None and t0 < last_t:
                    bad.append(f"rendering {rid}/{uid}: out-of-order timecode {t0} < {last_t}")
                last_t = t0

        # Scenes
        scene_ids: set[str] = set()
        for sc in rend.get("scenes", []):
            scid = sc.get("id")
            if not scid:
                bad.append(f"rendering {rid}: scene missing id")
                continue
            if scid in scene_ids:
                bad.append(f"rendering {rid}: duplicate scene id {scid!r}")
            scene_ids.add(scid)
            if sc.get("annotation_depth", "partial") not in SCENE_DEPTHS:
                bad.append(f"rendering {rid}/scene {scid}: unknown annotation_depth {sc.get('annotation_depth')!r}")
            if sc.get("t_start") is not None and sc.get("t_end") is not None and sc["t_start"] > sc["t_end"]:
                bad.append(f"rendering {rid}/scene {scid}: t_start > t_end")
            for uid in sc.get("unit_ids", []):
                if uid not in unit_ids:
                    bad.append(f"rendering {rid}/scene {scid}: unknown unit_id {uid!r}")
        for u in rend.get("units", []):
            if u.get("scene_id") is not None and u["scene_id"] not in scene_ids:
                bad.append(f"rendering {rid}/{u.get('id', '?')}: unknown scene_id {u['scene_id']!r}")

        # Discourse (D)
        disc = rend.get("discourse") or {}
        d_status = disc.get("status", "unannotated")
        if d_status not in COMPLETENESS:
            bad.append(f"rendering {rid}: invalid discourse.status {d_status!r}")
        primary_edges_by_id: dict[str, dict[str, Any]] = {}
        if disc.get("primary"):
            bad.extend(
                _validate_discourse_graph(
                    disc["primary"],
                    rend,
                    label=f"rendering {rid}/D.primary",
                    protected=withhold,
                    allow_private_text=allow_private_text,
                    allow_partial=d_status in ("partial", "machine_draft", "draft"),
                )
            )
            for e in [*disc["primary"].get("relations", []), *disc["primary"].get("secondary", [])]:
                if e.get("id"):
                    primary_edges_by_id[e["id"]] = e
        for dkey, dgraph in (disc.get("drafts") or {}).items():
            if dgraph:
                bad.extend(
                    _validate_discourse_graph(
                        dgraph,
                        rend,
                        label=f"rendering {rid}/D.drafts.{dkey}",
                        protected=withhold,
                        allow_private_text=allow_private_text,
                        allow_partial=dkey == "machine" or d_status in ("partial", "machine_draft"),
                    )
                )

        # Correspondence (M)
        corr = rend.get("correspondence") or {}
        m_status = corr.get("status", "unannotated")
        if m_status not in CORRESPONDENCE_COMPLETENESS:
            bad.append(f"rendering {rid}: invalid correspondence.status {m_status!r}")

        graphs = graphs_of(rend)

        def _check_map(cmap: dict[str, Any], mlabel: str, primary: bool, check_coverage: bool) -> None:
            bound = cmap.get("graph_binding") or {}
            gname = bound.get("graph", "primary")
            if primary and gname != "primary":
                bad.append(f"{mlabel}: bound to D.{gname}, but a primary map is read with the primary graph")
            waived = bound.get("unbound") is True and not (primary and m_status in ("complete", "adjudicated"))
            if not waived and (why := binding.problem(cmap, graphs.get(gname), f"D.{gname}", mlabel)):
                bad.append(why)
            edge_set = set(binding.edges(graphs.get(gname)))
            mids: set[str] = set()
            mapped_edges: set[str] = set()
            for entry in cmap.get("entries", []):
                mid = entry.get("id", "?")
                if mid in mids:
                    bad.append(f"{mlabel}: duplicate entry id {mid!r}")
                mids.add(mid)
                act = entry.get("act")
                if act not in I.ACTS:
                    bad.append(f"{mlabel}/{mid}: unknown act {act!r}")
                has_edge = entry.get("edge_id") is not None
                has_units = bool(entry.get("unit_ids"))
                if act != "omits" and has_edge == has_units:
                    bad.append(f"{mlabel}/{mid}: give either unit_ids or edge_id")
                for uid in entry.get("unit_ids", []):
                    if uid not in unit_ids:
                        bad.append(f"{mlabel}/{mid}: unit {uid!r} does not exist")
                if has_edge:
                    if not waived and entry["edge_id"] not in edge_set:
                        bad.append(f"{mlabel}/{mid}: discourse has no edge {entry['edge_id']!r}")
                    mapped_edges.add(entry["edge_id"])
                urefs = entry.get("u_refs", [])
                for x in urefs:
                    if x not in u_known:
                        bad.append(f"{mlabel}/{mid}: domain has no {x!r}")
                if not urefs and act != "omits":
                    if entry.get("verdict") not in ("organisational", "unsupported", "indeterminate"):
                        bad.append(f"{mlabel}/{mid}: maps to nothing in domain, so it needs a verdict saying why")
                if urefs and entry.get("verdict") is not None:
                    bad.append(f"{mlabel}/{mid}: verdict is computed from domain; do not record one")
                if entry.get("uncertainty", "certain") not in UNCERTAINTY:
                    bad.append(f"{mlabel}/{mid}: unknown uncertainty {entry.get('uncertainty')!r}")
                if entry.get("presents") is not None:
                    for ptype in entry["presents"]:
                        if ptype not in I.U_TYPES:
                            bad.append(f"{mlabel}/{mid}: unknown presents type {ptype!r}")
            if check_coverage and primary_edges_by_id:
                for eid, e in primary_edges_by_id.items():
                    if e.get("rel") in I.INFERENTIAL and eid not in mapped_edges:
                        bad.append(f"{mlabel}: inferential edge {eid} ({e['rel']}) has no correspondence entry")

        if corr.get("primary"):
            _check_map(
                corr["primary"],
                f"rendering {rid}/M.primary",
                primary=True,
                check_coverage=strict and d_status in ("complete", "adjudicated") and m_status in ("complete", "adjudicated"),
            )
        for mkey, mmap in (corr.get("drafts") or {}).items():
            if mmap:
                _check_map(mmap, f"rendering {rid}/M.drafts.{mkey}", primary=False, check_coverage=False)

        # Disclosure order & custom schedules
        disc_ord = rend.get("disclosure") or {}
        if disc_ord.get("policy", "charitable") not in ("charitable", "strict"):
            bad.append(f"rendering {rid}: invalid disclosure.policy {disc_ord.get('policy')!r}")
        for sched_name, seq in [("order", disc_ord.get("order", [])), *(disc_ord.get("custom_schedules") or {}).items()]:
            if len(set(seq)) != len(seq):
                bad.append(f"rendering {rid}: disclosure schedule {sched_name!r} has duplicate unit IDs")
            for uid in seq:
                if uid not in unit_ids:
                    bad.append(f"rendering {rid}: disclosure schedule {sched_name!r} references unknown unit {uid!r}")

        # Cross-scene / cross-unit links
        xl_ids: set[str] = set()
        for xl in rend.get("cross_links", []):
            xid = xl.get("id", "?")
            if xid in xl_ids:
                bad.append(f"rendering {rid}: duplicate cross_link id {xid!r}")
            xl_ids.add(xid)
            if xl.get("kind") not in CROSS_LINK_KINDS:
                bad.append(f"rendering {rid}/cross_link {xid}: unknown kind {xl.get('kind')!r}")
            if xl.get("signal_basis", "unstated") not in SIGNAL_BASES:
                bad.append(f"rendering {rid}/cross_link {xid}: unknown signal_basis {xl.get('signal_basis')!r}")
            if xl.get("uncertainty", "certain") not in UNCERTAINTY:
                bad.append(f"rendering {rid}/cross_link {xid}: unknown uncertainty {xl.get('uncertainty')!r}")
            for sk in ("from_scene", "to_scene"):
                if xl.get(sk) is not None and xl[sk] not in scene_ids:
                    bad.append(f"rendering {rid}/cross_link {xid}: unknown {sk} {xl[sk]!r}")
            for uk in ("from_units", "to_units"):
                for uid in xl.get(uk, []):
                    if uid not in unit_ids:
                        bad.append(f"rendering {rid}/cross_link {xid}: unknown unit {uid!r} in {uk}")
            for uref in xl.get("u_refs", []):
                if uref not in u_known:
                    bad.append(f"rendering {rid}/cross_link {xid}: unknown U ref {uref!r}")
            if xl.get("provenance_ref") is not None and xl["provenance_ref"] not in prov_ids:
                bad.append(f"rendering {rid}/cross_link {xid}: unknown provenance_ref {xl['provenance_ref']!r}")

    return bad


# --- Lossless migration from legacy D/U/M/Q cases ------------------------------------------------


def _legacy_discourse_to_v1(
    D: dict[str, Any],
    edus: list[dict[str, Any]],
    *,
    annotator: str = "adjudicated",
    provenance_ref: str | None = None,
    scope: str = "rendering",
    scene_id: str | None = None,
) -> dict[str, Any]:
    alt_by_edge: dict[str, list[dict[str, Any]]] = {}
    for n in D.get("notes", []):
        if n.get("on") and n.get("alt"):
            alt_by_edge.setdefault(n["on"], []).append({"rel": n["alt"], "why": n.get("why", "")})

    relations = []
    for r in D.get("relations", []):
        item: dict[str, Any] = {
            "id": r["id"],
            "rel": r["rel"],
            "scene_id": scene_id,
            "uncertainty": "ambiguous" if r["id"] in alt_by_edge else "certain",
            "alternatives": alt_by_edge.get(r["id"], []),
            "extensions": {},
        }
        if "parts" in r:
            item["parts"] = [list(p) for p in r["parts"]]
            item["parts_units"] = [_span_units(edus, p) for p in r["parts"]]
        else:
            item["nucleus"] = list(r["nucleus"])
            item["satellite"] = list(r["satellite"])
            item["nucleus_units"] = _span_units(edus, r["nucleus"])
            item["satellite_units"] = _span_units(edus, r["satellite"])
        relations.append(item)

    secondary = []
    for e in D.get("secondary", []):
        secondary.append({
            "id": e["id"],
            "rel": e["rel"],
            "source": list(e["source"]),
            "target": list(e["target"]),
            "source_units": _span_units(edus, e["source"]),
            "target_units": _span_units(edus, e["target"]),
            "scene_id": scene_id,
            "uncertainty": "ambiguous" if e["id"] in alt_by_edge else "certain",
            "alternatives": alt_by_edge.get(e["id"], []),
            "extensions": {},
        })

    signals = []
    for s in D.get("signals", []):
        sig: dict[str, Any] = {
            "id": s["id"],
            "on": s["on"],
            "type": s["type"],
            "subtype": s["subtype"],
            "unit_id": s.get("edu"),
            "span": {
                "char_start": s.get("start"),
                "char_end": s.get("end"),
            },
            "extensions": {},
        }
        if "text" in s:
            sig["text"] = s["text"]
        signals.append(sig)

    return {
        "annotator": annotator,
        "provenance_ref": provenance_ref,
        "scope": scope,
        "relations": relations,
        "secondary": secondary,
        "signals": signals,
        "notes": copy.deepcopy(D.get("notes", [])),
    }


def _legacy_map_to_v1(
    M: dict[str, Any],
    *,
    annotator: str | None = None,
    provenance_ref: str | None = None,
) -> dict[str, Any]:
    entries = []
    for m in M.get("map", []):
        entries.append({
            "id": m["id"],
            "act": m["act"],
            "unit_ids": list(m.get("at", [])),
            "edge_id": m.get("edge"),
            "u_refs": list(m.get("u", [])),
            "hedged": m.get("hedged"),
            "presents": list(m["presents"]) if m.get("presents") is not None else None,
            "verdict": m.get("verdict"),
            "uncertainty": "indeterminate" if m.get("verdict") == "indeterminate" else "certain",
            "alternatives": [],
            "note": m.get("note"),
            "extensions": {},
        })
    legacy_extra = {k: copy.deepcopy(v) for k, v in M.items() if k not in ("annotator", "map", "reviewer_differs", "graph")}
    out: dict[str, Any] = {
        "annotator": annotator or M.get("annotator", "adjudicated"),
        "provenance_ref": provenance_ref,
        "graph_binding": {"unbound": True} if (M.get("graph") or {}).get("unbound") else None,
        "entries": entries,
        "reviewer_differs": copy.deepcopy(M.get("reviewer_differs", {})),
    }
    if legacy_extra:
        out["legacy_extra"] = legacy_extra
    return out


def _bind_migrated(
    case_dir: Path,
    ann: str | None,
    cmap: dict[str, Any],
    d_primary: dict[str, Any] | None,
    d_drafts: dict[str, Any],
    provenance: list[dict[str, Any]],
) -> None:
    """Bind a migrated map to the converted form of the graph file it belongs with.

    A map file that records its graph (`dens bind`, or an export) must find that digest in the folder. `M.json` without a
    record belongs with `D.json`. An annotator's map without one could have been written against `D.json`, which is what the
    runbook gives them, or against their own graph, and the repository holds both. Where the edges it uses are the same in
    the two, that makes no difference. Where they aren't, the map stays an unbound draft until someone runs `dens bind`.
    """
    mfile = case_dir / (f"M.{ann}.json" if ann else "M.json")
    record = read(mfile).get("graph") or {}
    if record.get("unbound"):
        return
    graphs = {**({"primary": d_primary} if d_primary else {}), **d_drafts}
    files = {k: case_dir / ("D.json" if k == "primary" else f"D.{k}.json") for k in graphs}
    if record.get("sha256"):
        found = {k: binding.file_digest(read(f)) for k, f in files.items()}
        # A primary map is read with the primary graph, so it can't fall back to a draft that happens to match
        order = ["primary"] if ann is None else ["primary", *sorted(d_drafts)]
        name = next((k for k in order if found.get(k) == record["sha256"]), None)
        if name is None:
            have = ", ".join(f"{files[k].name} {found[k]}" for k in order if k in found) or "no graph"
            raise CaseError(f"{mfile}: graph binding mismatch. It was written against {record['sha256']}; found {have}")
        how = "by the digest recorded in the map"
    else:
        name = "primary" if d_primary else (ann if ann in d_drafts else None)
        if name is None:
            if binding.references(cmap):
                raise CaseError(f"{mfile}: it references edges, and there is no graph to bind it to")
            return
        if ann in d_drafts and d_primary:
            own = binding.changed(binding.edges(d_primary), d_drafts[ann], binding.references(cmap))
            if own:
                why = f"no recorded digest, and {', '.join(own)} differ between D.json and D.{ann}.json"
                cmap["graph_binding"] = {"unbound": True, "why": why}
                return
        how = "by its place in the folder, since the map records no digest"
    try:
        cmap["graph_binding"] = binding.bind(cmap, graphs[name], name)
    except CaseError as exc:
        raise CaseError(f"{mfile}: {exc}") from exc
    if record.get("rebound"):
        cmap["graph_binding"]["rebound"] = copy.deepcopy(record["rebound"])
    note = next(p for p in provenance if p["id"] == cmap["provenance_ref"])
    note["notes"] = f"Bound to {files[name].name} {how}."


def _source_from_meta(src_id: str, meta_source: Any, protected: bool) -> dict[str, Any] | None:
    if not meta_source:
        return None
    if isinstance(meta_source, str):
        return {
            "id": src_id,
            "kind": "other",
            "rights": "protected" if protected else "public",
            "repo": None,
            "commit": None,
            "path": meta_source,
            "uri": None,
            "sha256": None,
            "language": "en",
            "edition": None,
            "variant": None,
            "locator": {},
            "notes": None,
            "extensions": {},
        }
    if isinstance(meta_source, dict):
        file_path = meta_source.get("file")
        kind = "subtitle_srt" if (file_path or "").endswith(".srt") else ("git_file" if meta_source.get("repo") else "other")
        locator = {k: v for k, v in meta_source.items() if k not in ("repo", "commit", "file", "sha256", "uri", "url")}
        return {
            "id": src_id,
            "kind": kind,
            "rights": "protected" if protected else "public",
            "repo": meta_source.get("repo"),
            "commit": meta_source.get("commit"),
            "path": file_path,
            "uri": meta_source.get("uri") or meta_source.get("url"),
            "sha256": meta_source.get("sha256"),
            "language": "en",
            "edition": None,
            "variant": None,
            "locator": locator,
            "notes": None,
            "extensions": {},
        }
    return None


def _migrate_single_rendering(
    case_dir: Path,
    *,
    rendering_id: str,
    default_audience_ref: str | None,
    sources_index: dict[tuple[Any, ...], str],
    sources_list: list[dict[str, Any]],
    provenance_list: list[dict[str, Any]],
    corpus: str | Path | None = None,
) -> dict[str, Any]:
    meta = read(case_dir / "case.json")
    protected = bool(meta.get("rights")) or (
        isinstance(meta.get("source"), dict) and meta["source"].get("repo") == "qu-reeds/dens-corpus"
    )
    # Hydrate private text only if corpus explicitly passed
    text_by_uid: dict[str, str] = {}
    if corpus and not all("text" in u for u in meta.get("units", [])):
        ufile = Path(corpus) / "annotations" / meta["id"] / "units.json"
        if ufile.exists():
            text_by_uid = {u["id"]: u["text"] for u in read(ufile)["units"]}

    # Register immutable source ref (deduplicated by (repo, commit, path))
    src_ref: str | None = None
    meta_src = meta.get("source")
    if isinstance(meta_src, dict):
        key = (meta_src.get("repo"), meta_src.get("commit"), meta_src.get("file"))
        if key not in sources_index:
            sid = f"src_{len(sources_list) + 1}"
            src_obj = _source_from_meta(sid, meta_src, protected)
            if src_obj:
                # Keep rendering-specific locators on rendering.source_locator rather than deduplicated source
                src_obj["locator"] = {}
                sources_list.append(src_obj)
                sources_index[key] = sid
        src_ref = sources_index.get(key)
        src_locator = {k: v for k, v in meta_src.items() if k not in ("repo", "commit", "file", "sha256", "uri", "url")}
    elif isinstance(meta_src, str):
        key = ("str", meta_src)
        if key not in sources_index:
            sid = f"src_{len(sources_list) + 1}"
            src_obj = _source_from_meta(sid, meta_src, protected)
            if src_obj:
                sources_list.append(src_obj)
                sources_index[key] = sid
        src_ref = sources_index.get(key)
        src_locator = {}
    else:
        src_locator = {}

    units: list[dict[str, Any]] = []
    edu_ord = 0
    for u in meta.get("units", []):
        kind = u.get("kind", "edu")
        if kind == "edu":
            edu_ord += 1
        unit_text = u.get("text")
        if unit_text is None and u["id"] in text_by_uid:
            unit_text = text_by_uid[u["id"]]
            if u.get("sha256") and sha(unit_text) != u["sha256"]:
                raise CaseError(f"{meta['id']}/{u['id']}: private text does not match recorded sha256")
        u_sha = u.get("sha256") or (sha(unit_text) if unit_text is not None else None)
        word_count = u.get("n", len(unit_text.split()) if unit_text else 0)
        entry: dict[str, Any] = {
            "id": u["id"],
            "stable_id": make_stable_id(rendering_id, u["id"], u_sha),
            "ordinal": edu_ord if kind == "edu" else None,
            "kind": kind,
            "scene_id": None,
            "source_ref": src_ref,
            "span": {"char_start": None, "char_end": None, "cue_start": None, "cue_end": None},
            "timecode": {"t_start": u.get("t"), "t_end": u.get("t1")},
            "word_count": word_count,
            "sha256": u_sha,
            "supersedes": [],
            "extensions": {},
        }
        if unit_text is not None:
            entry["text"] = unit_text
        units.append(entry)

    edus = [u for u in units if u["kind"] == "edu"]

    # Discourse layer (D.json + D.*.json drafts)
    d_primary = None
    d_drafts: dict[str, Any] = {}
    if (case_dir / "D.json").exists():
        d_raw = read(case_dir / "D.json")
        pid = f"prov_mig_{rendering_id}_d"
        provenance_list.append(new_provenance(
            pid, "migrate", actor_kind="tool", actor_id="dens.artifact.migrate_case",
            inputs=[{"ref": _portable_path(case_dir / "D.json"), "sha256": sha((case_dir / "D.json").read_text(encoding="utf-8"))}],
            target={"rendering_id": rendering_id, "scene_id": None, "layer": "discourse.primary"},
            timestamp="2026-12-30T00:00:00Z",
        ))
        d_primary = _legacy_discourse_to_v1(d_raw, edus, annotator="adjudicated", provenance_ref=pid)
    for df in sorted(case_dir.glob("D.*.json")):
        ann = df.name[2:-5]
        d_raw = read(df)
        pid = f"prov_mig_{rendering_id}_d_{ann}"
        provenance_list.append(new_provenance(
            pid, "migrate", actor_kind="tool", actor_id="dens.artifact.migrate_case",
            inputs=[{"ref": _portable_path(df), "sha256": sha(df.read_text(encoding="utf-8"))}],
            target={"rendering_id": rendering_id, "scene_id": None, "layer": f"discourse.drafts.{ann}"},
            timestamp="2026-12-30T00:00:00Z",
        ))
        d_drafts[ann] = _legacy_discourse_to_v1(d_raw, edus, annotator=ann, provenance_ref=pid)

    d_status = "adjudicated" if d_primary else ("draft" if d_drafts else "unannotated")

    # Correspondence layer (M.json + M.*.json drafts)
    m_primary = None
    m_drafts: dict[str, Any] = {}
    if (case_dir / "M.json").exists():
        m_raw = read(case_dir / "M.json")
        pid = f"prov_mig_{rendering_id}_m"
        provenance_list.append(new_provenance(
            pid, "migrate", actor_kind="tool", actor_id="dens.artifact.migrate_case",
            inputs=[{"ref": _portable_path(case_dir / "M.json"), "sha256": sha((case_dir / "M.json").read_text(encoding="utf-8"))}],
            target={"rendering_id": rendering_id, "scene_id": None, "layer": "correspondence.primary"},
            timestamp="2026-12-30T00:00:00Z",
        ))
        m_primary = _legacy_map_to_v1(m_raw, provenance_ref=pid)
    for mf in sorted(case_dir.glob("M.*.json")):
        ann = mf.name[2:-5]
        m_raw = read(mf)
        pid = f"prov_mig_{rendering_id}_m_{ann}"
        provenance_list.append(new_provenance(
            pid, "migrate", actor_kind="tool", actor_id="dens.artifact.migrate_case",
            inputs=[{"ref": _portable_path(mf), "sha256": sha(mf.read_text(encoding="utf-8"))}],
            target={"rendering_id": rendering_id, "scene_id": None, "layer": f"correspondence.drafts.{ann}"},
            timestamp="2026-12-30T00:00:00Z",
        ))
        m_drafts[ann] = _legacy_map_to_v1(m_raw, annotator=ann, provenance_ref=pid)

    m_status = "adjudicated" if m_primary else ("draft" if m_drafts else "unannotated")
    for ann, cmap in [(None, m_primary), *m_drafts.items()]:
        if cmap:
            _bind_migrated(case_dir, ann, cmap, d_primary, d_drafts, provenance_list)

    medium = "documentary_scene" if any(u["timecode"]["t_start"] is not None for u in units) else (
        "social_post" if "post" in meta.get("title", "").lower() or "social" in meta.get("situation", "").lower() else "tutorial"
    )
    return {
        "id": rendering_id,
        "legacy_case_id": meta["id"],
        "title": meta.get("title", rendering_id),
        "medium": medium,
        "situation": meta.get("situation", ""),
        "source_ref": src_ref,
        "source_locator": src_locator,
        "default_audience_ref": default_audience_ref,
        "parent_rendering_id": None,
        "rights": {
            "status": "protected" if protected else "public",
            "text_policy": "inline" if (not protected or corpus) else "withheld",
            "notice": meta.get("rights"),
        },
        "scenes": [],
        "units": units,
        "discourse": {
            "status": d_status,
            "primary": d_primary,
            "drafts": d_drafts,
            "extensions": {},
        },
        "correspondence": {
            "status": m_status,
            "primary": m_primary,
            "drafts": m_drafts,
            "extensions": {},
        },
        "disclosure": {
            "order": [u["id"] for u in units],
            "policy": "charitable",
            "custom_schedules": {},
            "extensions": {},
        },
        "cross_links": [],
        "extensions": {},
    }


def migrate_case(
    case_path: str | Path,
    *,
    project_id: str | None = None,
    corpus: str | Path | None = None,
    include_children: bool = True,
) -> dict[str, Any]:
    """Losslessly migrate a legacy D/U/M/Q case directory (or multi-version parent folder) to `dens.project.v1`."""
    root = Path(case_path)
    if not root.exists():
        raise CaseError(f"case path does not exist: {root}")

    has_self_case = (root / "case.json").exists()
    child_cases = sorted(p.parent for p in root.glob("*/case.json")) if include_children else []
    if not has_self_case and not child_cases:
        raise CaseError(f"{root}: no case.json found here or in immediate subdirectories")

    # Shared files live at root (or parent if single version subfolder passed)
    def _find_shared(name: str) -> Path | None:
        if (root / name).exists():
            return root / name
        if has_self_case and (root.parent / name).exists():
            return root.parent / name
        return None

    u_path = _find_shared("U.json")
    q_path = _find_shared("Q.json")
    aud_path = _find_shared("audience.json")
    wit_path = _find_shared("witness.json")

    first_meta = read(root / "case.json") if has_self_case else read(child_cases[0] / "case.json")
    protected = bool(first_meta.get("rights")) or (
        isinstance(first_meta.get("source"), dict) and first_meta["source"].get("repo") == "qu-reeds/dens-corpus"
    )
    pid = project_id or (first_meta["id"] if (has_self_case and not child_cases) else root.name)
    title = first_meta.get("title", pid) if (has_self_case and not child_cases) else root.name

    proj = new_project(
        pid,
        title,
        description=first_meta.get("situation", ""),
        protected=protected,
        notice=first_meta.get("rights"),
    )
    if protected and corpus:
        proj["project"]["rights"]["text_policy"] = "inline"

    # Populate domain (U)
    if u_path:
        u_raw = read(u_path)
        u_prov_id = "prov_mig_domain"
        proj["provenance"].append(new_provenance(
            u_prov_id, "migrate", actor_kind="tool", actor_id="dens.artifact.migrate_case",
            inputs=[{"ref": _portable_path(u_path), "sha256": sha(u_path.read_text(encoding="utf-8"))}],
            target={"rendering_id": None, "scene_id": None, "layer": "domain"},
            timestamp="2026-12-30T00:00:00Z",
        ))
        proj["domain"]["completeness"] = "adjudicated"
        proj["domain"]["evidence"] = [
            {
                "id": e["id"],
                "kind": e.get("kind", "document"),
                "source_ref": None,
                "source": e.get("source"),
                "anchor": e.get("anchor"),
                "supports": e.get("supports"),
                "limits": e.get("limits"),
                "extensions": {},
            }
            for e in u_raw.get("evidence", [])
        ]
        proj["domain"]["claims"] = [
            {
                "id": c["id"],
                "gloss": c["gloss"],
                "kind": c.get("kind", "fact"),
                "status": c["status"],
                "uncertainty": "certain",
                "conditions": c.get("conditions"),
                "evidence": list(c.get("evidence", [])),
                "witnesses": [],
                "note": c.get("note"),
                "provenance_refs": [u_prov_id],
                "extensions": {},
            }
            for c in u_raw.get("claims", [])
        ]
        proj["domain"]["relations"] = [
            {
                "id": r["id"],
                "type": r["type"],
                "premises": list(r["premises"]),
                "conclusion": r["conclusion"],
                "status": r["status"],
                "uncertainty": "certain",
                "conditions": r.get("conditions"),
                "gloss": r.get("gloss"),
                "evidence": list(r.get("evidence", [])),
                "witnesses": [],
                "note": r.get("note"),
                "provenance_refs": [u_prov_id],
                "extensions": {},
            }
            for r in u_raw.get("relations", [])
        ]
        proj["domain"]["rivals"] = [
            {
                "id": v["id"],
                "gloss": v["gloss"],
                "excluded_by": [list(g) for g in v.get("excluded_by", [])],
                "note": v.get("note"),
                "provenance_refs": [u_prov_id],
                "extensions": {},
            }
            for v in u_raw.get("rivals", [])
        ]
        proj["domain"]["audit_trail"] = {
            "gap_pass": list(u_raw.get("gap_pass", [])),
            "review_pass": list(u_raw.get("review_pass", [])),
        }

    # Typed witness from witness.json (if present)
    if wit_path:
        w_raw = read(wit_path)
        w_script = wit_path.parent / "witness.py"
        w_script_rel = _portable_path(w_script) if w_script.exists() else None
        w_src_id = None
        if w_script.exists():
            w_src_id = "src_witness_script"
            proj["sources"].append({
                "id": w_src_id,
                "kind": "witness_script",
                "rights": "public",
                "repo": "qu-reeds/dens",
                "commit": None,
                "path": w_script_rel,
                "uri": None,
                "sha256": sha(w_script.read_text(encoding="utf-8")),
                "language": "python",
                "edition": None,
                "variant": None,
                "locator": {},
                "notes": None,
                "extensions": {},
            })
        ev_wit_ids = [e["id"] for e in proj["domain"]["evidence"] if e.get("kind") == "run"]
        supports_u = sorted({
            x["id"]
            for x in [*proj["domain"]["claims"], *proj["domain"]["relations"]]
            if set(x.get("evidence", [])) & set(ev_wit_ids) and x["status"] != "contradicted"
        })
        refutes_u = sorted({
            x["id"]
            for x in [*proj["domain"]["claims"], *proj["domain"]["relations"]]
            if set(x.get("evidence", [])) & set(ev_wit_ids) and x["status"] == "contradicted"
        })
        wit_id = f"wit_{pid.replace('-', '_')}"
        proj["domain"]["witnesses"].append({
            "id": wit_id,
            "kind": "executable_check",
            "status": "verified" if all(w_raw.get("checks", {}).values()) else "contradicted",
            "title": f"Executable witness for {pid}",
            "source_ref": w_src_id,
            "evidence": ev_wit_ids,
            "supports_u": supports_u,
            "refutes_u": refutes_u,
            "scope": [],
            "conditions": None,
            "checks": copy.deepcopy(w_raw.get("checks", {})),
            "facts": copy.deepcopy(w_raw.get("facts", {})),
            "command": f"python {w_script_rel}" if w_script_rel else None,
            "provenance_refs": [],
            "extensions": {},
        })
        for x in [*proj["domain"]["claims"], *proj["domain"]["relations"]]:
            if x["id"] in supports_u or x["id"] in refutes_u:
                x["witnesses"].append(wit_id)

    # Audience (preserving any legacy extra keys such as `where` in extensions.legacy_extra)
    default_aud_id: str | None = None
    if aud_path:
        a_raw = read(aud_path)
        default_aud_id = a_raw.get("id", "default")
        aud_extra = {k: copy.deepcopy(v) for k, v in a_raw.items() if k not in ("id", "description", "claims", "relations")}
        proj["audiences"].append({
            "id": default_aud_id,
            "description": a_raw.get("description", ""),
            "claims": list(a_raw.get("claims", [])),
            "relations": list(a_raw.get("relations", [])),
            "extensions": {"legacy_extra": aud_extra} if aud_extra else {},
        })

    # Questions (Q)
    if q_path:
        q_raw = read(q_path)
        proj["objectives"]["frozen_at"] = q_raw.get("frozen")
        proj["objectives"]["questions"] = [
            {
                "id": q["id"],
                "text": q["text"],
                "kind": q.get("kind", "what"),
                "audience_ref": default_aud_id,
                "goal": copy.deepcopy(q["goal"]),
                "wrong": list(q.get("wrong", [])),
                "answer": q.get("answer"),
                "lure": q.get("lure"),
                "extensions": {},
            }
            for q in q_raw.get("questions", [])
        ]

    # Renderings
    sources_index: dict[tuple[Any, ...], str] = {}
    targets: list[tuple[str, Path]] = []
    if has_self_case:
        r_id = "original" if child_cases else first_meta["id"]
        targets.append((r_id, root))
    for ch in child_cases:
        targets.append((ch.name, ch))

    for r_id, cdir in targets:
        proj["renderings"].append(
            _migrate_single_rendering(
                cdir,
                rendering_id=r_id,
                default_audience_ref=default_aud_id,
                sources_index=sources_index,
                sources_list=proj["sources"],
                provenance_list=proj["provenance"],
                corpus=corpus,
            )
        )

    return proj


def export_legacy_case(
    project: dict[str, Any],
    out_dir: str | Path,
    *,
    rendering_id: str | None = None,
    scene_id: str | None = None,
) -> list[Path]:
    """Export a `dens.project.v1` artifact (or a single `scene_id` of a multi-scene rendering)
    back to the legacy D/U/M/Q case directory layout."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    sources_by_id = {s["id"]: s for s in project.get("sources", [])}

    renderings = [get_rendering(project, rendering_id)] if rendering_id else list(project.get("renderings", []))
    multi = len(renderings) > 1 and rendering_id is None

    # Shared files (U, Q, audience, witness)
    dom = project.get("domain") or {}
    if dom.get("claims") or dom.get("relations"):
        write(out / "U.json", _domain_u(project))
        written.append(out / "U.json")
    objs = project.get("objectives") or {}
    if objs.get("questions"):
        q_out: dict[str, Any] = {}
        if objs.get("frozen_at"):
            q_out["frozen"] = objs["frozen_at"]
        q_out["questions"] = [
            {k: v for k, v in {
                "id": q["id"],
                "text": q["text"],
                "kind": q.get("kind", "what"),
                "goal": copy.deepcopy(q["goal"]),
                "wrong": list(q.get("wrong", [])),
                "answer": q.get("answer"),
                "lure": q.get("lure"),
            }.items() if v is not None}
            for q in objs["questions"]
        ]
        write(out / "Q.json", q_out)
        written.append(out / "Q.json")
    if project.get("audiences"):
        aud = project["audiences"][0]
        aud_obj: dict[str, Any] = {
            "id": aud["id"],
            "description": aud.get("description", ""),
            "claims": list(aud.get("claims", [])),
            "relations": list(aud.get("relations", [])),
        }
        for k, v in ((aud.get("extensions") or {}).get("legacy_extra") or {}).items():
            aud_obj[k] = copy.deepcopy(v)
        write(out / "audience.json", aud_obj)
        written.append(out / "audience.json")
    exec_wits = [w for w in dom.get("witnesses", []) if w.get("kind") == "executable_check"]
    if exec_wits:
        w0 = exec_wits[0]
        write(out / "witness.json", {"facts": w0.get("facts", {}), "checks": w0.get("checks", {})})
        written.append(out / "witness.json")

    for rend in renderings:
        rdir = (out / rend["id"]) if multi else out
        rdir.mkdir(parents=True, exist_ok=True)
        units_list = rend.get("units", [])
        if scene_id is not None:
            sc = next((s for s in rend.get("scenes", []) if s["id"] == scene_id), None)
            if sc is None:
                raise CaseError(f"rendering {rend['id']!r}: unknown scene {scene_id!r}")
            by_id = {u["id"]: u for u in units_list}
            units_list = [by_id[uid] for uid in sc.get("unit_ids", []) if uid in by_id]
        unit_id_set = {u["id"] for u in units_list}

        meta: dict[str, Any] = {
            "id": f"{rend.get('legacy_case_id') or rend['id']}-{scene_id}" if scene_id else (rend.get("legacy_case_id") or rend["id"]),
            "title": rend.get("title", rend["id"]),
        }
        src_obj = sources_by_id.get(rend.get("source_ref"))
        if src_obj:
            src_dict = {
                k: v for k, v in {
                    "repo": src_obj.get("repo"),
                    "commit": src_obj.get("commit"),
                    "file": src_obj.get("path"),
                    **(rend.get("source_locator") or {}),
                }.items() if v is not None
            }
            if src_dict:
                meta["source"] = src_dict
        if rend.get("situation"):
            meta["situation"] = rend["situation"]
        if (rend.get("rights") or {}).get("notice"):
            meta["rights"] = rend["rights"]["notice"]
        meta["units"] = [_unit_to_legacy(u) for u in units_list]
        write(rdir / "case.json", meta)
        written.append(rdir / "case.json")

        disc = rend.get("discourse") or {}
        d_primary = disc.get("primary")
        exported: dict[str, dict[str, Any]] = {}  # graph name -> the graph file as written
        if d_primary and (d_primary.get("scope", "rendering") == "rendering" or scene_id is not None):
            d_leg = _discourse_to_legacy(d_primary, scene_id=scene_id)
            if d_leg and (d_leg["relations"] or d_leg["secondary"]):
                write(rdir / "D.json", d_leg)
                written.append(rdir / "D.json")
                exported["primary"] = d_leg
        for ann, dgraph in sorted((disc.get("drafts") or {}).items()):
            if dgraph and (dgraph.get("scope", "rendering") == "rendering" or scene_id is not None):
                d_leg = _discourse_to_legacy(dgraph, scene_id=scene_id)
                if d_leg and (d_leg["relations"] or d_leg["secondary"]):
                    write(rdir / f"D.{ann}.json", d_leg)
                    written.append(rdir / f"D.{ann}.json")
                    exported[ann] = d_leg
        graphs = graphs_of(rend)

        def _filter_map_for_export(cmap: dict[str, Any], mlabel: str) -> dict[str, Any]:
            """The map in its legacy form, carrying the digest of the graph file written beside it. A map that doesn't
            fit its graph is refused here: writing the pair out would give the mismatch a clean new record."""
            leg = _correspondence_to_legacy(cmap)
            bound = cmap.get("graph_binding") or {}
            gname = bound.get("graph", "primary")
            if bound.get("unbound"):
                leg["graph"] = {"unbound": True}
                return leg
            if why := binding.problem(cmap, graphs.get(gname), f"D.{gname}", f"rendering {rend['id']}/{mlabel}"):
                raise CaseError(f"cannot export. {why}")
            graph = graphs.get(gname)
            leg = _restrict_map(leg, graph, exported.get(gname))
            if gname in exported and bound.get("sha256"):
                leg["graph"] = binding.file_record(leg, exported[gname], "D.json" if gname == "primary" else f"D.{gname}.json")
                if bound.get("rebound"):
                    leg["graph"]["rebound"] = copy.deepcopy(bound["rebound"])
            return leg

        def _restrict_map(leg: dict[str, Any], graph: dict[str, Any] | None, written_graph: dict[str, Any] | None) -> dict[str, Any]:
            if scene_id is None and (not graph or graph.get("scope", "rendering") == "rendering"):
                return leg
            exported_edge_ids = set(binding.edges(written_graph))
            # When exporting a single scene or a per_scene rendering without rendering-wide D,
            # convert unexported edge refs to unit refs if possible, or restrict to scene units.
            d_edge_units: dict[str, list[str]] = {}
            if graph:
                for e in graph.get("relations", []):
                    us = [u for p in (e.get("parts_units") or []) for u in p] if "parts_units" in e else [*(e.get("nucleus_units") or []), *(e.get("satellite_units") or [])]
                    if us:
                        d_edge_units[e["id"]] = us
                for e in graph.get("secondary", []):
                    us = [*(e.get("source_units") or []), *(e.get("target_units") or [])]
                    if us:
                        d_edge_units[e["id"]] = us
            filtered = []
            for entry in leg["map"]:
                if entry["act"] == "omits":
                    filtered.append(entry)
                elif "edge" in entry:
                    if entry["edge"] in exported_edge_ids:
                        filtered.append(entry)
                    elif entry["edge"] in d_edge_units and set(d_edge_units[entry["edge"]]) <= unit_id_set:
                        e_copy = {k: v for k, v in entry.items() if k != "edge"}
                        e_copy["at"] = d_edge_units[entry["edge"]]
                        filtered.append(e_copy)
                elif entry.get("at") and set(entry["at"]) <= unit_id_set:
                    filtered.append(entry)
            leg["map"] = filtered
            return leg

        corr = rend.get("correspondence") or {}
        if corr.get("primary"):
            write(rdir / "M.json", _filter_map_for_export(corr["primary"], "M.primary"))
            written.append(rdir / "M.json")
        for ann, mmap in sorted((corr.get("drafts") or {}).items()):
            if mmap:
                write(rdir / f"M.{ann}.json", _filter_map_for_export(mmap, f"M.drafts.{ann}"))
                written.append(rdir / f"M.{ann}.json")

    return written


def export_rs4(
    project: dict[str, Any],
    rendering_id: str | None = None,
    *,
    annotator: str | None = None,
    scene_id: str | None = None,
) -> str:
    """Export a rendering's (or scene's) eRST discourse graph to rstWeb/GUM `.rs4` XML."""
    rend = get_rendering(project, rendering_id)
    disc = rend.get("discourse") or {}
    graph = (disc.get("drafts") or {}).get(annotator) if annotator else disc.get("primary")
    if not graph:
        raise CaseError(f"rendering {rend['id']!r}: no discourse graph found for annotator={annotator!r}")
    if scene_id is not None:
        sc = next((s for s in rend.get("scenes", []) if s["id"] == scene_id), None)
        if sc is None:
            raise CaseError(f"rendering {rend['id']!r}: unknown scene {scene_id!r}")
        by_id = {u["id"]: u for u in rend.get("units", [])}
        edus = [_unit_to_legacy(by_id[uid]) for uid in sc.get("unit_ids", []) if by_id[uid].get("kind", "edu") == "edu"]
    else:
        edus = [_unit_to_legacy(u) for u in rend.get("units", []) if u.get("kind", "edu") == "edu"]
    legacy_d = _discourse_to_legacy(graph, scene_id=scene_id)
    if all("text" in u for u in edus):
        erst.locate_signals(legacy_d, edus)
    return erst.to_rs4(legacy_d, edus)


# --- Redaction & private text hydration ----------------------------------------------------------

_PROTECTED_STRUCTURAL_KEYS = {
    "schema_version", "id", "stable_id", "sha256", "timestamp", "status", "text_policy",
    "kind", "rel", "type", "subtype", "act", "verdict", "uncertainty", "scope",
    "completeness", "medium", "annotation_depth", "signal_basis", "mode", "priority",
    "repo", "commit", "path", "uri", "language", "source_ref", "audience_ref",
    "default_audience_ref", "parent_rendering_id", "provenance_ref", "scene_id",
    "unit_id", "edge_id", "on", "legacy_case_id", "from_scene", "to_scene",
    "rendering_id", "layer", "stage", "tool", "model", "version", "policy",
}


def redact_project(
    project: dict[str, Any],
    *,
    scrub_n: int = 4,
    timestamp: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split a full-text project into a text-free public artifact and a private text sidecar.

    Removes all unit `text` and signal `text`, scrubs ANY non-structural string anywhere in the
    public artifact sharing >= `scrub_n` consecutive words with the protected text, and enforces
    `rights.status='protected'` with `text_policy='withheld'`.
    """
    pub = copy.deepcopy(project)
    sidecar: dict[str, Any] = {
        "schema_version": PRIVATE_TEXT_VERSION,
        "project_id": pub["project"]["id"],
        "renderings": {},
    }
    all_texts: list[str] = []

    pub["project"]["rights"]["status"] = "protected"
    pub["project"]["rights"]["text_policy"] = "withheld"
    if not pub["project"]["rights"].get("notice"):
        pub["project"]["rights"]["notice"] = "protected: text confined to private corpus"

    for rend in pub.get("renderings", []):
        r_side: dict[str, Any] = {"units": {}, "signals": {}}
        rend["rights"] = {
            "status": "protected",
            "text_policy": "withheld",
            "notice": (rend.get("rights") or {}).get("notice") or pub["project"]["rights"]["notice"],
        }
        for u in rend.get("units", []):
            if "text" in u and u["text"] is not None:
                t = u.pop("text")
                all_texts.append(t)
                r_side["units"][u["id"]] = {"sha256": u.get("sha256") or sha(t), "text": t}
        disc = rend.get("discourse") or {}
        for gname, g in [("primary", disc.get("primary")), *sorted((disc.get("drafts") or {}).items())]:
            if not g:
                continue
            s_map: dict[str, str] = {}
            for s in g.get("signals", []):
                if "text" in s and s["text"] is not None:
                    s_map[s["id"]] = s.pop("text")
            if s_map:
                r_side["signals"][gname] = s_map
        sidecar["renderings"][rend["id"]] = r_side

    # Scrub EVERY non-structural string across the ENTIRE public project (including project metadata,
    # sources notes/locators, domain, audiences, objectives, renderings, units.extensions, provenance, extensions).
    bank = redact.grams("\n".join(all_texts), scrub_n) if all_texts else set()
    scrubbed_count = 0
    if bank:
        def _scrub_walk(x: Any, key: str | None = None) -> Any:
            nonlocal scrubbed_count
            if isinstance(x, dict):
                return {k: _scrub_walk(v, k) for k, v in x.items()}
            if isinstance(x, list):
                return [_scrub_walk(v, key) for v in x]
            if isinstance(x, str) and key not in _PROTECTED_STRUCTURAL_KEYS and redact.grams(x, scrub_n) & bank:
                scrubbed_count += 1
                return redact.WITHHELD
            return x
        pub = _scrub_walk(pub)

    prov_id = f"prov_redact_{len(pub['provenance']) + 1}"
    pub["provenance"].append(new_provenance(
        prov_id,
        "redact",
        actor_kind="tool",
        actor_id="dens.artifact.redact_project",
        inputs=[{"ref": f"project:{project['project']['id']}", "sha256": canonical_hash(project)}],
        target={"rendering_id": None, "scene_id": None, "layer": "project"},
        metrics={"withheld_units": sum(len(r["units"]) for r in sidecar["renderings"].values()), "scrubbed_strings": scrubbed_count},
        notes=f"Stripped unit/signal text and scrubbed {scrubbed_count} string(s) sharing >= {scrub_n} words with protected text.",
        timestamp=timestamp,
    ))
    return pub, sidecar


def hydrate_project(
    project: dict[str, Any],
    sidecar: dict[str, Any],
    *,
    strict: bool = False,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Re-attach private unit/signal text from a `dens.private-text.v1` sidecar, verifying project_id and every SHA-256."""
    if sidecar.get("schema_version") != PRIVATE_TEXT_VERSION:
        raise CaseError(f"invalid private text sidecar version: {sidecar.get('schema_version')!r}")
    if sidecar.get("project_id") != project["project"]["id"]:
        raise CaseError(
            f"sidecar project_id {sidecar.get('project_id')!r} does not match project {project['project']['id']!r}"
        )
    out = copy.deepcopy(project)
    out["project"]["rights"]["text_policy"] = "inline"
    hydrated_units = 0
    missing_units = 0
    for rend in out.get("renderings", []):
        r_side = (sidecar.get("renderings") or {}).get(rend["id"])
        if not r_side:
            if strict:
                raise CaseError(f"sidecar has no rendering {rend['id']!r}")
            continue
        rend.setdefault("rights", {})["text_policy"] = "inline"
        u_map = r_side.get("units") or {}
        for u in rend.get("units", []):
            rec = u_map.get(u["id"])
            if rec is None:
                if u.get("text") is None:
                    missing_units += 1
                    if strict:
                        raise CaseError(f"sidecar missing text for {rend['id']}/{u['id']}")
                continue
            text = rec["text"]
            expected = u.get("sha256") or rec.get("sha256")
            if expected and sha(text) != expected:
                raise CaseError(f"{rend['id']}/{u['id']}: hydrated text sha256 mismatch")
            u["text"] = text
            hydrated_units += 1
        sig_maps = r_side.get("signals") or {}
        disc = rend.get("discourse") or {}
        for gname, g in [("primary", disc.get("primary")), *sorted((disc.get("drafts") or {}).items())]:
            if not g or gname not in sig_maps:
                continue
            for s in g.get("signals", []):
                if s["id"] in sig_maps[gname]:
                    s["text"] = sig_maps[gname][s["id"]]

    prov_id = f"prov_hydrate_{len(out['provenance']) + 1}"
    out["provenance"].append(new_provenance(
        prov_id,
        "hydrate",
        actor_kind="tool",
        actor_id="dens.artifact.hydrate_project",
        inputs=[{"ref": f"sidecar:{sidecar['project_id']}", "sha256": canonical_hash(sidecar)}],
        target={"rendering_id": None, "scene_id": None, "layer": "project"},
        metrics={"hydrated_units": hydrated_units, "missing_units": missing_units},
        notes=f"Hydrated {hydrated_units} unit(s) with SHA-256 verification ({missing_units} unhydrated).",
        timestamp=timestamp,
    ))
    return out


# --- Incremental annotation updates --------------------------------------------------------------


def _upsert_by_id(items: list[dict[str, Any]], record: dict[str, Any]) -> None:
    rid = record["id"]
    for i, existing in enumerate(items):
        if existing["id"] == rid:
            items[i] = copy.deepcopy(record)
            return
    items.append(copy.deepcopy(record))


def _recompute_ordinals(rend: dict[str, Any]) -> None:
    n = 0
    edu_ord: dict[str, int] = {}
    for u in rend.get("units", []):
        if u.get("kind", "edu") == "edu":
            n += 1
            u["ordinal"] = n
            edu_ord[u["id"]] = n
        else:
            u["ordinal"] = None

    # Keep rendering-scoped discourse ordinal spans synchronized with stable unit IDs
    disc = rend.get("discourse") or {}
    for graph in [disc.get("primary"), *(disc.get("drafts") or {}).values()]:
        if not graph or graph.get("scope", "rendering") != "rendering":
            continue
        def _sync(unit_ids: list[str] | None, fallback: list[int]) -> list[int]:
            if unit_ids:
                ords = [edu_ord[uid] for uid in unit_ids if uid in edu_ord]
                if ords:
                    return [min(ords), max(ords)]
            return fallback
        for r in graph.get("relations", []):
            if "parts" in r and r["parts"] is not None and r.get("parts_units"):
                r["parts"] = [_sync(us, p) for us, p in zip(r["parts_units"], r["parts"])]
            else:
                if r.get("nucleus_units"):
                    r["nucleus"] = _sync(r["nucleus_units"], r["nucleus"])
                if r.get("satellite_units"):
                    r["satellite"] = _sync(r["satellite_units"], r["satellite"])
        for e in graph.get("secondary", []):
            if e.get("source_units"):
                e["source"] = _sync(e["source_units"], e["source"])
            if e.get("target_units"):
                e["target"] = _sync(e["target_units"], e["target"])


def apply_update(
    project: dict[str, Any],
    operations: list[dict[str, Any]],
    *,
    actor_kind: str = "tool",
    actor_id: str = "dens.artifact.apply_update",
    model: str | None = None,
    notes: str | None = None,
    timestamp: str | None = None,
    validate: bool = True,
    allow_private_text: bool = False,
) -> dict[str, Any]:
    """Apply incremental, deterministic updates to a project artifact without re-running untouched layers."""
    before_hash = canonical_hash(project)
    updated = copy.deepcopy(project)
    touched: list[str] = []

    for op in operations:
        kind = op.get("op")
        if kind == "upsert_source":
            _upsert_by_id(updated["sources"], op["source"])
            touched.append(f"source:{op['source']['id']}")
        elif kind == "upsert_claim":
            rec = copy.deepcopy(op["claim"])
            rec.setdefault("kind", "fact")
            rec.setdefault("uncertainty", "certain")
            rec.setdefault("evidence", [])
            rec.setdefault("witnesses", [])
            rec.setdefault("provenance_refs", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["domain"]["claims"], rec)
            if updated["domain"]["completeness"] == "unannotated":
                updated["domain"]["completeness"] = "partial"
            touched.append(f"claim:{rec['id']}")
        elif kind == "upsert_relation":
            rec = copy.deepcopy(op["relation"])
            rec.setdefault("uncertainty", "certain")
            rec.setdefault("evidence", [])
            rec.setdefault("witnesses", [])
            rec.setdefault("provenance_refs", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["domain"]["relations"], rec)
            if updated["domain"]["completeness"] == "unannotated":
                updated["domain"]["completeness"] = "partial"
            touched.append(f"relation:{rec['id']}")
        elif kind == "upsert_rival":
            rec = copy.deepcopy(op["rival"])
            rec.setdefault("excluded_by", [])
            rec.setdefault("provenance_refs", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["domain"]["rivals"], rec)
            touched.append(f"rival:{rec['id']}")
        elif kind == "upsert_evidence":
            rec = copy.deepcopy(op["evidence"])
            rec.setdefault("kind", "document")
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["domain"]["evidence"], rec)
            touched.append(f"evidence:{rec['id']}")
        elif kind == "upsert_witness":
            rec = copy.deepcopy(op["witness"])
            rec.setdefault("evidence", [])
            rec.setdefault("supports_u", [])
            rec.setdefault("refutes_u", [])
            rec.setdefault("scope", [])
            rec.setdefault("checks", {})
            rec.setdefault("facts", {})
            rec.setdefault("provenance_refs", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["domain"]["witnesses"], rec)
            touched.append(f"witness:{rec['id']}")
        elif kind == "upsert_audience":
            rec = copy.deepcopy(op["audience"])
            rec.setdefault("claims", [])
            rec.setdefault("relations", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["audiences"], rec)
            touched.append(f"audience:{rec['id']}")
        elif kind == "upsert_question":
            rec = copy.deepcopy(op["question"])
            rec.setdefault("kind", "what")
            rec.setdefault("wrong", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["objectives"]["questions"], rec)
            touched.append(f"question:{rec['id']}")
        elif kind == "upsert_objective":
            rec = copy.deepcopy(op["objective"])
            rec.setdefault("mode", "charitable")
            rec.setdefault("priority", "required")
            rec.setdefault("targets", {})
            rec.setdefault("extensions", {})
            _upsert_by_id(updated["objectives"]["authorial"], rec)
            touched.append(f"objective:{rec['id']}")
        elif kind == "upsert_rendering":
            _upsert_by_id(updated["renderings"], op["rendering"])
            touched.append(f"rendering:{op['rendering']['id']}")
        elif kind == "upsert_scene":
            rend = get_rendering(updated, op["rendering_id"])
            _upsert_by_id(rend["scenes"], op["scene"])
            touched.append(f"scene:{rend['id']}/{op['scene']['id']}")
        elif kind == "upsert_unit":
            rend = get_rendering(updated, op["rendering_id"])
            rec = copy.deepcopy(op["unit"])
            insert_at = op.get("index")
            existing_idx = next((i for i, u in enumerate(rend["units"]) if u["id"] == rec["id"]), None)
            if existing_idx is not None:
                prev_sid = rend["units"][existing_idx]["stable_id"]
                if prev_sid != rec.get("stable_id") and prev_sid not in rec.get("supersedes", []):
                    rec.setdefault("supersedes", []).append(prev_sid)
                rend["units"][existing_idx] = rec
            elif insert_at is not None:
                rend["units"].insert(insert_at, rec)
                if rec["id"] not in rend["disclosure"]["order"]:
                    rend["disclosure"]["order"].insert(insert_at, rec["id"])
            else:
                rend["units"].append(rec)
                if rec["id"] not in rend["disclosure"]["order"]:
                    rend["disclosure"]["order"].append(rec["id"])
            _recompute_ordinals(rend)
            touched.append(f"unit:{rend['id']}/{rec['id']}")
        elif kind == "edit_unit_text":
            rend = get_rendering(updated, op["rendering_id"])
            u = next((x for x in rend["units"] if x["id"] == op["unit_id"]), None)
            if u is None:
                raise CaseError(f"edit_unit_text: unknown unit {op['unit_id']!r} in {rend['id']!r}")
            new_text = op["text"]
            new_sha = sha(new_text)
            old_sid = u["stable_id"]
            new_sid = make_stable_id(rend["id"], u["id"], new_sha)
            if old_sid != new_sid and old_sid not in u.setdefault("supersedes", []):
                u["supersedes"].append(old_sid)
            u["text"] = new_text
            u["sha256"] = new_sha
            u["stable_id"] = new_sid
            u["word_count"] = len(new_text.split())
            touched.append(f"unit_text:{rend['id']}/{u['id']}")
        elif kind == "set_discourse":
            rend = get_rendering(updated, op["rendering_id"])
            target_key = op.get("draft")
            graph = copy.deepcopy(op["graph"])
            if target_key:
                rend["discourse"]["drafts"][target_key] = graph
                if rend["discourse"]["status"] == "unannotated":
                    rend["discourse"]["status"] = op.get("status", "draft")
            else:
                rend["discourse"]["primary"] = graph
                rend["discourse"]["status"] = op.get("status", "adjudicated")
            touched.append(f"discourse:{rend['id']}:{target_key or 'primary'}")
        elif kind == "set_correspondence":
            rend = get_rendering(updated, op["rendering_id"])
            target_key = op.get("draft")
            mode = op.get("mode", "replace")
            cmap = copy.deepcopy(op["correspondence"])
            mlabel = f"{rend['id']}/M.{f'drafts.{target_key}' if target_key else 'primary'}"
            if mode == "merge":
                dest = rend["correspondence"]["drafts"].get(target_key) if target_key else rend["correspondence"].get("primary")
                if dest:
                    held = dest.get("graph_binding") or {}
                    if not held.get("sha256") and binding.references(dest):
                        raise CaseError(f"set_correspondence: {mlabel} is unbound. Naming a graph for new entries would claim the old "
                                        "ones were written against it too. Replace the whole map, with `graph`")
                    if held.get("sha256"):
                        # New entries join a map that must still fit its graph. They don't move it to another.
                        graph = graphs_of(rend).get(held["graph"])
                        if why := binding.problem(dest, graph, f"D.{held['graph']}", mlabel):
                            raise CaseError(f"set_correspondence: {why}")
                        if op.get("graph", held["graph"]) != held["graph"]:
                            raise CaseError(f"set_correspondence: {mlabel} is bound to {held['graph']}, not {op['graph']}")
                        if binding.references(cmap) and not op.get("graph"):
                            raise CaseError(f"set_correspondence: {mlabel}: entries that name an edge need `graph`, the graph they were written against")
                    for entry in cmap.get("entries", []):
                        _upsert_by_id(dest["entries"], entry)
                    cmap = dest
                    if held.get("sha256"):
                        cmap["graph_binding"] = {**held, **binding.bind(cmap, graph, held["graph"])}
            before = (rend["correspondence"]["drafts"].get(target_key) if target_key else rend["correspondence"].get("primary")) or {}
            before = before.get("graph_binding") or {}
            if op.get("graph") and not (cmap.get("graph_binding") or {}).get("sha256"):
                if op["graph"] not in graphs_of(rend):
                    raise CaseError(f"set_correspondence: {rend['id']} has no graph {op['graph']!r}")
                cmap["graph_binding"] = binding.bind(cmap, graphs_of(rend)[op["graph"]], op["graph"])
            now = cmap.get("graph_binding") or {}
            if now.get("sha256") and before.get("sha256") not in (None, now["sha256"]):
                # Replacing a map must not be a way round rebinding it
                graph = graphs_of(rend).get(now["graph"])
                shared = [x for x in binding.references(cmap) if x in before.get("edges", {})]
                diff = binding.check_changes(before.get("edges", {}), graph, shared, op.get("accept_changed", ()), mlabel)
                now["rebound"] = [*before.get("rebound", []), {"digest": binding.DIGEST, "from": before["sha256"], "to": now["sha256"], "changed": diff}]
                touched.append(f"rebind:{mlabel}:{before['sha256'][:12]}->{now['sha256'][:12]}:changed={'+'.join(diff) or 'none'}")
            if target_key:
                rend["correspondence"]["drafts"][target_key] = cmap
                if rend["correspondence"]["status"] == "unannotated":
                    rend["correspondence"]["status"] = op.get("status", "draft")
            else:
                rend["correspondence"]["primary"] = cmap
                rend["correspondence"]["status"] = op.get("status", "adjudicated")
            touched.append(f"correspondence:{rend['id']}:{target_key or 'primary'}")
        elif kind == "rebind_correspondence":
            rend = get_rendering(updated, op["rendering_id"])
            target_key, gname = op.get("draft"), op.get("graph", "primary")
            corr = rend["correspondence"]
            cmap = (corr.get("drafts") or {}).get(target_key) if target_key else corr.get("primary")
            graph = graphs_of(rend).get(gname)
            what = f"{rend['id']}/M.{f'drafts.{target_key}' if target_key else 'primary'}"
            if cmap is None or graph is None:
                raise CaseError(f"rebind_correspondence: {what} or the graph {gname!r} does not exist")
            old = (cmap.get("graph_binding") or {}).get("sha256", "")
            cmap["graph_binding"], diff = binding.rebind(cmap, graph, gname, op.get("accept_changed", ()), what)
            touched.append(f"rebind:{what}:{old[:12]}->{cmap['graph_binding']['sha256'][:12]}:changed={'+'.join(diff) or 'none'}")
        elif kind == "set_disclosure_schedule":
            rend = get_rendering(updated, op["rendering_id"])
            name = op.get("name")
            if name:
                rend["disclosure"]["custom_schedules"][name] = list(op["order"])
                touched.append(f"schedule:{rend['id']}:{name}")
            else:
                rend["disclosure"]["order"] = list(op["order"])
                if op.get("policy"):
                    rend["disclosure"]["policy"] = op["policy"]
                touched.append(f"schedule:{rend['id']}:order")
        elif kind == "upsert_cross_link":
            rend = get_rendering(updated, op["rendering_id"])
            rec = copy.deepcopy(op["cross_link"])
            rec.setdefault("signal_basis", "unstated")
            rec.setdefault("uncertainty", "certain")
            rec.setdefault("u_refs", [])
            rec.setdefault("extensions", {})
            _upsert_by_id(rend["cross_links"], rec)
            touched.append(f"cross_link:{rend['id']}/{rec['id']}")
        elif kind == "remove_cross_link":
            rend = get_rendering(updated, op["rendering_id"])
            rend["cross_links"] = [x for x in rend["cross_links"] if x["id"] != op["cross_link_id"]]
            touched.append(f"remove_cross_link:{rend['id']}/{op['cross_link_id']}")
        elif kind == "set_extension":
            ns = op["namespace"]
            payload = copy.deepcopy(op["data"])
            target_type = op.get("target", "project")
            if target_type == "project":
                updated.setdefault("extensions", {})[ns] = payload
            elif target_type == "claim":
                item = next((c for c in updated["domain"]["claims"] if c["id"] == op["id"]), None)
                if item is None:
                    raise CaseError(f"set_extension: unknown claim {op['id']!r}")
                item.setdefault("extensions", {})[ns] = payload
            elif target_type == "relation":
                item = next((r for r in updated["domain"]["relations"] if r["id"] == op["id"]), None)
                if item is None:
                    raise CaseError(f"set_extension: unknown relation {op['id']!r}")
                item.setdefault("extensions", {})[ns] = payload
            elif target_type == "witness":
                item = next((w for w in updated["domain"]["witnesses"] if w["id"] == op["id"]), None)
                if item is None:
                    raise CaseError(f"set_extension: unknown witness {op['id']!r}")
                item.setdefault("extensions", {})[ns] = payload
            elif target_type == "rendering":
                rend = get_rendering(updated, op["rendering_id"])
                rend.setdefault("extensions", {})[ns] = payload
            elif target_type == "unit":
                rend = get_rendering(updated, op["rendering_id"])
                u = next((x for x in rend["units"] if x["id"] == op["id"]), None)
                if u is None:
                    raise CaseError(f"set_extension: unknown unit {op['id']!r} in {rend['id']!r}")
                u.setdefault("extensions", {})[ns] = payload
            else:
                raise CaseError(f"set_extension: unknown target {target_type!r}")
            touched.append(f"ext:{target_type}:{ns}")
        else:
            raise CaseError(f"unknown update operation {kind!r}")

    prov_id = f"prov_upd_{len(updated['provenance']) + 1}"
    updated["provenance"].append(new_provenance(
        prov_id,
        "update",
        actor_kind=actor_kind,
        actor_id=actor_id,
        model=model,
        inputs=[{"ref": f"project:{project['project']['id']}", "sha256": before_hash}],
        target={"rendering_id": None, "scene_id": None, "layer": ",".join(touched)},
        notes=notes or f"Applied {len(operations)} incremental update(s): {', '.join(touched)}",
        timestamp=timestamp,
    ))

    if validate:
        errs = validate_project(updated, allow_private_text=allow_private_text)
        if errs:
            raise CaseError("incremental update failed validation: " + "; ".join(errs[:6]))
    return updated
