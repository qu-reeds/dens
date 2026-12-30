"""Pluggable deterministic effect semantics, objective evaluation, cross-scene reach and rendering comparison.

Reader state K(t) / Gamma(t) is NEVER stored inside `dens.project.v1`. Every evaluator in this module
computes derived quantities deterministically from the persisted artifact and tags its output with
`schema_version: "dens.analysis.v1"` and `derived: true`.

External research lines (such as witness-dependent inferential capability or bounded-focus discourse
accessibility) plug in by implementing `EffectSemantics` and registering via `register(...)` or the
`dens.semantics` Python entry-point group, reading their own namespaced `extensions` slots plus core
D/U/M/Q fields without modifying the core artifact format.
"""
from __future__ import annotations

import importlib.metadata
from typing import Any, Protocol, runtime_checkable

from . import binding, disclose, ground, inventory as I, measures
from .artifact import (
    ANALYSIS_VERSION,
    _discourse_to_legacy,
    _unit_to_legacy,
    canonical_hash,
    get_audience,
    get_rendering,
    resolve_schedule,
    select_layers,
    to_case,
)
from .model import Case, CaseError

EPISTEMIC_LIMITS = (
    "Derived quantities are computed deterministically from the supplied domain model (U), "
    "correspondence (M), discourse graph (D), audience prior and objectives. They do not establish "
    "human comprehension, verify the truth of ungrounded claims, or define a universal density score."
)


@runtime_checkable
class EffectSemantics(Protocol):
    id: str
    version: str
    description: str
    capabilities: tuple[str, ...]

    def evaluate(
        self,
        project: dict[str, Any],
        rendering_id: str | None = None,
        *,
        audience_id: str | None = None,
        schedule: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]: ...


_REGISTRY: dict[str, EffectSemantics] = {}
_ENTRYPOINTS_LOADED = False


def register(semantics: EffectSemantics) -> None:
    """Register an effect semantics evaluator by its `id`."""
    _REGISTRY[semantics.id] = semantics


def unregister(semantics_id: str) -> None:
    _REGISTRY.pop(semantics_id, None)


def _load_entry_points() -> None:
    global _ENTRYPOINTS_LOADED
    if _ENTRYPOINTS_LOADED:
        return
    _ENTRYPOINTS_LOADED = True
    try:
        eps = importlib.metadata.entry_points(group="dens.semantics")
    except Exception:
        return
    for ep in eps:
        try:
            obj = ep.load()
            sem = obj() if isinstance(obj, type) else obj
            if isinstance(sem, EffectSemantics):
                _REGISTRY.setdefault(sem.id, sem)
        except Exception:
            continue


def get(semantics_id: str = "closure.v1") -> EffectSemantics:
    _load_entry_points()
    if semantics_id not in _REGISTRY:
        raise CaseError(f"unknown effect semantics {semantics_id!r}; available: {sorted(_REGISTRY)}")
    return _REGISTRY[semantics_id]


def list_semantics() -> list[dict[str, Any]]:
    _load_entry_points()
    return [
        {
            "id": s.id,
            "version": s.version,
            "description": s.description,
            "capabilities": list(s.capabilities),
        }
        for _, s in sorted(_REGISTRY.items())
    ]


# --- Annotated-evidence summary (strictly separated from derived quantities) ---------------------


def annotated_evidence_summary(project: dict[str, Any], rendering: dict[str, Any]) -> dict[str, Any]:
    dom = project.get("domain") or {}
    disc = rendering.get("discourse") or {}
    d_primary = disc.get("primary") or {}
    corr = rendering.get("correspondence") or {}
    m_primary = corr.get("primary") or {}
    edus = [u for u in rendering.get("units", []) if u.get("kind", "edu") == "edu"]
    return {
        "project_id": project["project"]["id"],
        "rendering_id": rendering["id"],
        "rights": rendering.get("rights") or project["project"]["rights"],
        "sources_count": len(project.get("sources", [])),
        "domain_completeness": dom.get("completeness", "unannotated"),
        "claims_count": len(dom.get("claims", [])),
        "relations_count": len(dom.get("relations", [])),
        "rivals_count": len(dom.get("rivals", [])),
        "evidence_count": len(dom.get("evidence", [])),
        "witnesses_count": len(dom.get("witnesses", [])),
        "questions_count": len((project.get("objectives") or {}).get("questions", [])),
        "authorial_objectives_count": len((project.get("objectives") or {}).get("authorial", [])),
        "scenes_count": len(rendering.get("scenes", [])),
        "units_count": len(rendering.get("units", [])),
        "edus_count": len(edus),
        "discourse_status": disc.get("status", "unannotated"),
        "discourse_scope": d_primary.get("scope") if d_primary else None,
        "discourse_relations_count": len(d_primary.get("relations", [])),
        "discourse_secondary_count": len(d_primary.get("secondary", [])),
        "discourse_signals_count": len(d_primary.get("signals", [])),
        "discourse_drafts": sorted((disc.get("drafts") or {}).keys()),
        "correspondence_status": corr.get("status", "unannotated"),
        "correspondence_entries_count": len(m_primary.get("entries", [])),
        "correspondence_drafts": sorted((corr.get("drafts") or {}).keys()),
        "cross_links_count": len(rendering.get("cross_links", [])),
        "provenance_records_count": len(project.get("provenance", [])),
    }


def _make_receipt(
    project: dict[str, Any],
    rendering: dict[str, Any],
    *,
    semantics: EffectSemantics,
    audience_id: str,
    schedule: str | None,
    options: dict[str, Any],
    derived_quantities: dict[str, Any],
) -> dict[str, Any]:
    out = {
        "schema_version": ANALYSIS_VERSION,
        "derived": True,
        "project_id": project["project"]["id"],
        "project_digest": canonical_hash(project),
        "rendering_id": rendering["id"],
        "audience_id": audience_id,
        "schedule": schedule or "order",
        "semantics": {
            "id": semantics.id,
            "version": semantics.version,
            "options": options,
        },
        "graphs": graph_roles(rendering, options.get("annotator"), options.get("map_annotator")),
        "annotated_evidence": annotated_evidence_summary(project, rendering),
        "derived_quantities": derived_quantities,
        "epistemic_limits": EPISTEMIC_LIMITS,
    }
    if ignored := sorted(
        r["id"] for r in project["domain"]["relations"] if (r.get("extensions") or {}).get("witness_premises")
    ):
        out["not_honoured"] = [{"extension": "witness_premises", "on": ignored,
                                "effect": f"{semantics.id} reads these relations without their witness requirement"}]
    return out


def graph_roles(rendering: dict[str, Any], annotator: str | None = None, map_annotator: str | None = None) -> list[dict[str, Any]]:
    """Which graph an analysis read, in which role, and the map bound to it. An engine that reads a second graph,
    such as one for retrieval costs, adds a row with its own role."""
    gname, graph, mname, cmap = select_layers(rendering, annotator, map_annotator)
    if not graph:
        return []
    return [{"role": "correspondence", "graph": gname, "sha256": binding.graph_digest(graph), "map": mname if cmap else None}]


# --- Helpers: per-scene discourse audit, cross-scene reach, authorial objectives -----------------


def _per_scene_discourse_audit(rendering: dict[str, Any], disc: dict[str, Any] | None, case: Case) -> list[dict[str, Any]]:
    """Audit per-scene eRST edges when a multi-scene rendering uses `scope='per_scene'`."""
    if not disc or disc.get("scope", "rendering") != "per_scene" or not case.U or not case.M:
        return []
    scenes_by_id = {s["id"]: s for s in rendering.get("scenes", [])}
    units_by_id = {u["id"]: u for u in rendering.get("units", [])}
    out = []
    scene_ids = sorted({r.get("scene_id") for r in disc.get("relations", []) if r.get("scene_id")})
    for sid in scene_ids:
        sc = scenes_by_id.get(sid)
        if not sc:
            continue
        sc_units = [_unit_to_legacy(units_by_id[uid]) for uid in sc.get("unit_ids", []) if uid in units_by_id]
        sc_d = _discourse_to_legacy(disc, scene_id=sid)
        sc_edge_ids = {e["id"] for e in [*sc_d["relations"], *sc_d["secondary"]]}
        sc_unit_set = set(sc.get("unit_ids", []))
        sc_map = [
            m for m in case.M["map"]
            if m.get("edge") in sc_edge_ids
            or (m.get("at") and set(m["at"]) <= sc_unit_set)
            or m.get("act") == "omits"
        ]
        sub = object.__new__(Case)
        sub.path = case.path
        sub.id = f"{rendering['id']}:{sid}"
        sub.meta = {"id": sub.id, "units": sc_units}
        sub.units = sc_units
        sub.audience = case.audience
        sub.D = sc_d
        sub.U = case.U
        sub.M = {"map": sc_map}
        sub.Q = case.Q
        sub.acts = case.acts
        sub._index()
        rows = disclose.audit(sub)
        out.append({
            "scene_id": sid,
            "edus": len(sub.edus),
            "relations": len(sc_d["relations"]),
            "secondary": len(sc_d["secondary"]),
            "signals": len(sc_d["signals"]),
            "audit": rows,
        })
    return out


def _evaluate_cross_links(
    rendering: dict[str, Any],
    timeline_states: list[disclose.State] | None,
    schedule_order: list[str],
    *,
    is_custom_order: bool = False,
) -> dict[str, Any]:
    links = rendering.get("cross_links", [])
    if not links:
        return {"count": 0, "links": [], "median_lag_s": None, "max_lag_s": None, "by_kind": {}}
    units_by_id = {u["id"]: u for u in rendering.get("units", [])}
    scenes_by_id = {s["id"]: s for s in rendering.get("scenes", [])}
    ord_idx = {uid: i for i, uid in enumerate(schedule_order)}
    state_by_unit = {s.unit: s for s in (timeline_states or [])[1:]}

    rows = []
    lags_s: list[float] = []
    by_kind: dict[str, int] = {}

    for xl in links:
        kind = xl["kind"]
        by_kind[kind] = by_kind.get(kind, 0) + 1
        f_units = xl.get("from_units") or (scenes_by_id.get(xl.get("from_scene"), {}).get("unit_ids", [])[:1])
        t_units = xl.get("to_units") or (scenes_by_id.get(xl.get("to_scene"), {}).get("unit_ids", [])[-1:])

        f_idx = max((ord_idx[u] for u in f_units if u in ord_idx), default=None)
        t_idx = max((ord_idx[u] for u in t_units if u in ord_idx), default=None)
        lag_units = (t_idx - f_idx) if (f_idx is not None and t_idx is not None) else None

        # Compute timecode lag when timed; under a custom reordered schedule, original broadcast
        # timestamps do not reflect schedule elapsed time, so lag_s is None and broadcast_lag_s is kept separately.
        f_t = max(((units_by_id[u].get("timecode") or {}).get("t_start") for u in f_units if u in units_by_id and (units_by_id[u].get("timecode") or {}).get("t_start") is not None), default=None)
        t_t = max(((units_by_id[u].get("timecode") or {}).get("t_start") for u in t_units if u in units_by_id and (units_by_id[u].get("timecode") or {}).get("t_start") is not None), default=None)
        if f_t is None and xl.get("from_scene") in scenes_by_id:
            f_t = scenes_by_id[xl["from_scene"]].get("t_start")
        if t_t is None and xl.get("to_scene") in scenes_by_id:
            t_t = scenes_by_id[xl["to_scene"]].get("t_start")
        raw_lag_s = round(t_t - f_t, 2) if (f_t is not None and t_t is not None) else None
        lag_s = None if is_custom_order else raw_lag_s
        if lag_s is not None:
            lags_s.append(lag_s)

        # Check whether target state has warranted/disclosed u_refs
        u_refs = list(xl.get("u_refs", []))
        target_unit = t_units[-1] if t_units else None
        target_state = state_by_unit.get(target_unit) if target_unit else (timeline_states[-1] if timeline_states else None)
        reached = []
        missing = []
        if target_state is not None:
            for x in u_refs:
                if x in target_state.warranted or x in target_state.rels:
                    reached.append(x)
                else:
                    missing.append(x)

        row: dict[str, Any] = {
            "id": xl["id"],
            "kind": kind,
            "from_scene": xl.get("from_scene"),
            "to_scene": xl.get("to_scene"),
            "from_units": f_units,
            "to_units": t_units,
            "lag_units": lag_units,
            "lag_s": lag_s,
            "direction": "forward" if (lag_units is None or lag_units >= 0) else "inverted",
            "signal_basis": xl.get("signal_basis", "unstated"),
            "uncertainty": xl.get("uncertainty", "certain"),
            "u_refs": u_refs,
            "u_reached_at_target": reached,
            "u_missing_at_target": missing,
        }
        if is_custom_order and raw_lag_s is not None:
            row["broadcast_lag_s"] = raw_lag_s
        rows.append(row)

    lags_sorted = sorted(lags_s)
    return {
        "count": len(rows),
        "by_kind": by_kind,
        "forward_count": sum(1 for r in rows if r["direction"] == "forward"),
        "inverted_count": sum(1 for r in rows if r["direction"] == "inverted"),
        "median_lag_s": lags_sorted[len(lags_sorted) // 2] if lags_sorted else None,
        "max_lag_s": max(lags_sorted) if lags_sorted else None,
        "links": rows,
    }


def _compute_reveals(
    timeline_states: list[disclose.State],
    case: Case,
    order_ids: list[str],
    is_custom_order: bool,
) -> list[dict[str, Any]]:
    """Compute reveal rows from a timeline, keeping retro lag non-negative on custom schedules."""
    order_pos = {uid: i for i, uid in enumerate(order_ids)}
    rv_rows = []
    for a_st, b_st in zip(timeline_states, timeline_states[1:]):
        ex = {c: r for c, r in b_st.explained.items() if c not in a_st.explained}
        if is_custom_order:
            b_idx = order_pos.get(b_st.unit, int(b_st.pos))
            retro = {
                c: b_idx - order_pos[b_st.first[c]]
                for c in ex
                if b_st.first[c] != b_st.unit and b_st.first[c] in order_pos
            }
        else:
            retro = {
                c: b_st.pos - case.position(b_st.first[c])
                for c in ex
                if b_st.first[c] != b_st.unit
            }
        ans = [q for q, v in b_st.answers.items() if v == "licensed" and a_st.answers[q] != "licensed"]
        lost = [q for q, v in b_st.answers.items() if v in ("misled", "conflicted") and a_st.answers[q] not in ("misled", "conflicted")]
        gone = [v for v in a_st.live if v not in b_st.live]
        if ex or ans or lost or gone or b_st.new:
            rv_rows.append({
                "unit": b_st.unit, "pos": b_st.pos, "disclosed": sorted(b_st.new),
                "answers": ans, "misled": lost, "explained": sorted(ex), "retro": retro,
                "excluded": gone, "per_element": round((len(ans) + len(ex)) / max(len(b_st.new), 1), 2),
            })
    return rv_rows


def evaluate_objectives(
    project: dict[str, Any],
    *,
    final_charitable: disclose.State | None,
    final_strict: disclose.State | None,
    reveals_list: list[dict[str, Any]],
    audit_rows: list[dict[str, Any]],
    reveals_strict: list[dict[str, Any]] | None = None,
    strict_map_keys: set[str] | None = None,
    evaluated_audience_id: str | None = None,
    audience_resolver: Any | None = None,
) -> list[dict[str, Any]]:
    """Deterministically evaluate every authorial objective declared in `objectives.authorial`."""
    out = []

    def _retro_index(rv_list: list[dict[str, Any]]) -> dict[str, float]:
        idx: dict[str, float] = {}
        for rv in rv_list:
            for c, lag in (rv.get("retro") or {}).items():
                idx[c] = max(idx.get(c, 0.0), lag)
        return idx

    default_retro_char = _retro_index(reveals_list)
    default_retro_strict = _retro_index(reveals_strict if reveals_strict is not None else reveals_list)

    for obj in (project.get("objectives") or {}).get("authorial", []):
        kind = obj["kind"]
        mode = obj.get("mode", "charitable")
        obj_aud = obj.get("audience_ref")
        target_aud = obj_aud or evaluated_audience_id

        st_char = final_charitable
        st_strict = final_strict
        retro_char = default_retro_char
        retro_strict = default_retro_strict
        if obj_aud and evaluated_audience_id and obj_aud != evaluated_audience_id and audience_resolver is not None:
            resolved = audience_resolver(obj_aud)
            if resolved is not None:
                st_char, st_strict, rv_c, rv_s = resolved
                retro_char = _retro_index(rv_c)
                retro_strict = _retro_index(rv_s)

        st = st_strict if mode == "strict" else st_char
        retro_by_claim = retro_strict if mode == "strict" else retro_char
        tg = obj.get("targets") or {}
        if st is None:
            out.append({
                "id": obj["id"],
                "kind": kind,
                "mode": mode,
                "audience_id": target_aud,
                "priority": obj.get("priority", "required"),
                "satisfied": False,
                "reasons": ["rendering has no evaluated domain/correspondence state"],
            })
            continue

        reasons: list[str] = []
        if kind in ("answer_question", "preserve_capability"):
            if not any(tg.get(k) for k in ("questions", "claims", "relations", "rivals", "forbid")):
                reasons.append("objective declares no targets")
            for qid in tg.get("questions", []):
                ans = st.answers.get(qid)
                if ans != "licensed":
                    reasons.append(f"question {qid} is {ans} (expected licensed)")
            for cid in tg.get("claims", []):
                if cid not in st.warranted:
                    reasons.append(f"claim {cid} is not warranted")
            for rid in tg.get("relations", []):
                if rid not in st.rels:
                    reasons.append(f"relation {rid} is not disclosed")
            for vid in tg.get("rivals", []):
                if vid in st.live:
                    reasons.append(f"rival {vid} is still live")
            for fid in tg.get("forbid", []):
                if fid in st.apparent or fid in st.rels:
                    reasons.append(f"forbidden element {fid} is disclosed or apparent")
        elif kind == "explain_known":
            if not (tg.get("claims") or tg.get("relations")):
                reasons.append("objective declares no targets")
            for cid in tg.get("claims", []):
                if cid not in st.explained:
                    reasons.append(f"claim {cid} has no accessible explanatory relation")
            for rid in tg.get("relations", []):
                if rid not in st.rels:
                    reasons.append(f"explanatory relation {rid} is not disclosed")
        elif kind == "distinguish_rivals":
            if not tg.get("rivals"):
                reasons.append("objective declares no targets")
            for vid in tg.get("rivals", []):
                if vid in st.live:
                    reasons.append(f"rival {vid} is not excluded")
        elif kind == "delayed_reveal":
            if not tg.get("claims"):
                reasons.append("objective declares no targets")
            min_lag = obj.get("min_retro_lag") or 0.0
            for cid in tg.get("claims", []):
                if cid not in retro_by_claim:
                    reasons.append(f"claim {cid} was not retrospectively explained")
                elif retro_by_claim[cid] < min_lag:
                    reasons.append(f"claim {cid} retrospective lag {retro_by_claim[cid]} < {min_lag}")
        elif kind == "qualify_scope":
            target_rels = set(tg.get("relations", []))
            for row in audit_rows:
                if mode == "strict" and strict_map_keys is not None and row.get("edge") not in strict_map_keys:
                    continue
                if row.get("overstated") and (not target_rels or set(row.get("u", [])) & target_rels):
                    reasons.append(f"edge {row['edge']} overstates qualified relation(s) {row['u']}")
        elif kind == "avoid_misleading":
            for qid, ans in st.answers.items():
                if ans in ("misled", "conflicted") and (not tg.get("questions") or qid in tg["questions"]):
                    reasons.append(f"question {qid} is {ans}")
            for fid in tg.get("forbid", []):
                if fid in st.apparent or fid in st.rels:
                    reasons.append(f"misleading element {fid} became apparent/disclosed")
            for row in audit_rows:
                is_presented = (
                    (row.get("edge") in strict_map_keys)
                    if (mode == "strict" and strict_map_keys is not None)
                    else bool(row.get("presented"))
                )
                if is_presented and row.get("verdict") in ("mistyped", "unsupported", "contradicted"):
                    if not tg.get("forbid") or set(row.get("u", [])) & set(tg["forbid"]):
                        reasons.append(f"edge {row['edge']} has counterfeit verdict {row['verdict']} ({row['u']})")

        out.append({
            "id": obj["id"],
            "kind": kind,
            "mode": mode,
            "audience_id": target_aud,
            "priority": obj.get("priority", "required"),
            "satisfied": not reasons,
            "reasons": sorted(reasons),
        })
    return out


# --- Built-in Semantics 1: `closure.v1` ----------------------------------------------------------


class ClosureSemantics:
    """Default `dens` semantics: forward closure over disclosed claims and U relations (strict + charitable)."""

    id = "closure.v1"
    version = "1.0"
    description = "Forward-closure disclosure semantics matching dens.disclose and dens.measures (strict and charitable)."
    capabilities = ("timeline", "audit", "profile", "leverage", "bridges", "objectives", "cross_scene")

    def evaluate(
        self,
        project: dict[str, Any],
        rendering_id: str | None = None,
        *,
        audience_id: str | None = None,
        schedule: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        opts = dict(options or {})
        threshold = opts.get("threshold", I.WARRANTED)
        annotator = opts.get("annotator")
        map_annotator = opts.get("map_annotator")
        include_timeline = opts.get("include_timeline", True)

        rend = get_rendering(project, rendering_id)
        aud = get_audience(project, audience_id, rend)
        case = to_case(project, rend["id"], annotator=annotator, map_annotator=map_annotator, audience_id=aud["id"], schedule=schedule)
        order_ids, is_custom_order = resolve_schedule(rend, schedule)
        order_arg = order_ids if is_custom_order else None

        # Surface measures: for per_scene partial discourse, normalize eRST rates by annotated EDUs
        raw_surface = measures.surface(case)
        total_edus = len(case.edus)
        _, graph, _, _ = select_layers(rend, annotator, map_annotator)
        if graph and case.D:
            if graph.get("scope", "rendering") == "per_scene":
                ann_scenes = {r.get("scene_id") for r in graph.get("relations", []) if r.get("scene_id")}
                units_by_id = {u["id"]: u for u in rend.get("units", [])}
                ann_edus = sum(
                    1
                    for s in rend.get("scenes", [])
                    if s["id"] in ann_scenes
                    for uid in s.get("unit_ids", [])
                    if uid in units_by_id and units_by_id[uid].get("kind", "edu") == "edu"
                )
            else:
                ann_edus = total_edus
            raw_surface["annotated_discourse_edus"] = ann_edus
            raw_surface["discourse_coverage_ratio"] = ann_edus / max(total_edus, 1)
            if ann_edus > 0 and ann_edus != total_edus:
                E = disclose.edges(case)
                raw_surface["inferential_per_edu"] = sum(e["rel"] in I.INFERENTIAL for e in E.values()) / ann_edus
                raw_surface["signals_per_edu"] = len(case.D.get("signals", [])) / ann_edus
                raw_surface["dm_annotated_per_edu"] = sum(
                    s["type"] in ("dm", "orphan") for s in case.D.get("signals", [])
                ) / ann_edus

        derived: dict[str, Any] = {
            "surface": {k: (v if isinstance(v, int) else round(v, 3)) for k, v in raw_surface.items()},
        }

        T_char: list[disclose.State] | None = None
        T_strict: list[disclose.State] | None = None
        audit_rows: list[dict[str, Any]] = []
        rv_rows: list[dict[str, Any]] = []
        rv_rows_strict: list[dict[str, Any]] = []
        strict_map_keys: set[str] | None = None

        if case.U and case.M:
            T_char = disclose.timeline(case, threshold, order=order_arg, acts=I.DISCLOSING)
            T_strict = disclose.timeline(case, threshold, order=order_arg, acts=I.STRICT)
            s0, s_end = T_char[0], T_char[-1]
            audit_rows = disclose.audit(case)
            strict_map_keys = {
                m.get("edge") or "+".join(m.get("at", []))
                for m in case.M["map"]
                if m["act"] in I.STRICT
            }

            rv_rows = _compute_reveals(T_char, case, order_ids, is_custom_order)
            rv_rows_strict = _compute_reveals(T_strict, case, order_ids, is_custom_order)

            # Compute leverage via exact final-state evaluation (identical to measures.leverage, O(U) instead of O(U*N))
            full_gain = measures.gain(s0, s_end)
            C_idx, _ = ground.index(case.U)
            aud_claims = set(case.audience.get("claims", []))
            aud_rels = set(case.audience.get("relations", []))
            text_claims = {x for m in case.M["map"] if m["act"] in I.DISCLOSING for x in m.get("u", []) if x in C_idx}
            text_rels = {x for m in case.M["map"] if m["act"] in I.DISCLOSING for x in m.get("u", []) if x not in C_idx}
            lev: dict[str, list[str]] = {}
            for x in sorted({el for st in T_char[1:] for el in st.new}):
                g_drop = aud_claims | (text_claims - {x})
                r_drop = aud_rels | (text_rels - {x})
                f_drop = {c: u for c, u in s_end.first.items() if c != x}
                end_drop = disclose._evaluate(case, disclose.State(s_end.unit, s_end.pos, g_drop, r_drop, f_drop), threshold)
                lost = full_gain - measures.gain(s0, end_drop)
                lost.discard(f"why:{x}")
                lev[x] = sorted(lost)

            # Keep charitable bridges aligned with answers_charitable even when disclosure.policy == "strict"
            orig_acts = case.acts
            try:
                case.acts = I.DISCLOSING
                br = measures.bridges(case, threshold)
            finally:
                case.acts = orig_acts

            rows_presented = [r for r in audit_rows if r["presented"]]
            v_counts = {k: sum(r["verdict"] == k for r in rows_presented) for k in [*I.VERDICTS, "unmapped"]}
            claims_presented = sum(v_counts[k] for k in measures.LINKS)
            linkage = {
                "presented": claims_presented,
                "in_discourse": sum(r["inferential"] for r in rows_presented if r["verdict"] in measures.LINKS),
                **{k: n for k, n in v_counts.items() if n},
                "counterfeit": v_counts["mistyped"] + v_counts["unsupported"] + v_counts["contradicted"],
                "overstated": sum(r["overstated"] for r in rows_presented),
                "implied_false": sum(not r["presented"] and r["verdict"] in measures.LINKS[3:] for r in audit_rows),
            }
            q_end = s_end.answers
            strict_end = T_strict[-1]
            manifest = {
                "questions": len(q_end),
                "prior": sum(x == "licensed" for x in s0.answers.values()),
                "licensed": sum(x == "licensed" for x in q_end.values()),
                "licensed_strict": sum(x == "licensed" for x in strict_end.answers.values()),
                "misled": sum(x in ("misled", "conflicted") for x in q_end.values()),
                "misled_strict": sum(x in ("misled", "conflicted") for x in strict_end.answers.values()),
                "explained": len(s_end.explained),
                "retro": sum(len(r["retro"]) for r in rv_rows),
                "rivals_excluded": len(s0.live) - len(s_end.live),
                "rivals_live": list(s_end.live),
                "gain": len(full_gain),
                "gain_per_100_words": round(100 * len(full_gain) / max(case.words(), 1), 2),
            }
            peak = max(rv_rows, key=lambda r: (len(r["answers"]) + len(r["explained"]) + len(r["excluded"]), -r["pos"]), default=None)
            derived.update({
                "linkage": linkage,
                "manifest": manifest,
                "answers_charitable": s_end.answers,
                "answers_strict": strict_end.answers,
                "explained_charitable": dict(s_end.explained),
                "explained_strict": dict(strict_end.explained),
                "rivals_live_charitable": list(s_end.live),
                "rivals_live_strict": list(strict_end.live),
                "leverage": lev,
                "bridges": br,
                "audit": audit_rows,
                "reveals": rv_rows,
                "peak": peak,
            })
            if include_timeline:
                derived["timeline"] = [
                    {
                        "unit": s.unit,
                        "pos": s.pos,
                        "new": sorted(s.new),
                        "warranted_count": len(s.warranted),
                        "rels_count": len(s.rels),
                        "answers": dict(s.answers),
                        "explained": dict(s.explained),
                        "live_rivals": list(s.live),
                    }
                    for s in T_char
                ]

        # Per-scene eRST audit if episode uses scope='per_scene'
        per_scene = _per_scene_discourse_audit(rend, graph, case)
        if per_scene:
            derived["per_scene_discourse"] = per_scene
            all_scene_audit = [row for sc in per_scene for row in sc["audit"]]
            if not audit_rows:
                audit_rows = all_scene_audit

        aud_cache: dict[str, tuple[disclose.State, disclose.State, list[dict[str, Any]], list[dict[str, Any]]] | None] = {}

        def _resolve_audience(other_aud_id: str):
            if other_aud_id in aud_cache:
                return aud_cache[other_aud_id]
            if not (case.U and case.M):
                aud_cache[other_aud_id] = None
                return None
            other_case = to_case(project, rend["id"], annotator=annotator, map_annotator=map_annotator, audience_id=other_aud_id, schedule=schedule)
            tc = disclose.timeline(other_case, threshold, order=order_arg, acts=I.DISCLOSING)
            ts = disclose.timeline(other_case, threshold, order=order_arg, acts=I.STRICT)
            res = (
                tc[-1],
                ts[-1],
                _compute_reveals(tc, other_case, order_ids, is_custom_order),
                _compute_reveals(ts, other_case, order_ids, is_custom_order),
            )
            aud_cache[other_aud_id] = res
            return res

        derived["objectives"] = evaluate_objectives(
            project,
            final_charitable=T_char[-1] if T_char else None,
            final_strict=T_strict[-1] if T_strict else None,
            reveals_list=rv_rows,
            audit_rows=audit_rows,
            reveals_strict=rv_rows_strict,
            strict_map_keys=strict_map_keys,
            evaluated_audience_id=aud["id"],
            audience_resolver=_resolve_audience,
        )
        derived["cross_scene"] = _evaluate_cross_links(rend, T_char, order_ids, is_custom_order=is_custom_order)

        return _make_receipt(
            project,
            rend,
            semantics=self,
            audience_id=aud["id"],
            schedule=schedule,
            options={"threshold": threshold, "annotator": annotator, "map_annotator": map_annotator},
            derived_quantities=derived,
        )


# --- Built-in Semantics 2: `scoped-witness.v1` (PR #3-compatible) -------------------------------


class ScopedWitnessSemantics:
    """PR #3-compatible scoped evidence & height-bounded witness semantics directly on `dens.project.v1`.

    Tracks accepted facts (`depths`), offered rules, accessible explanatory witnesses (`heights`),
    explicit assumption/evidence denials (`blocked`), and `how_true` witness enrichments at fixed
    accepted facts, without duplicating Lean proofs.
    """

    id = "scoped-witness.v1"
    version = "1.0"
    description = "Scoped-certificate, height-bounded witness accessibility semantics (PR #3 compatible)."
    capabilities = ("scoped_evidence", "height_budget", "how_true_enrichment", "blocked_diagnostics")

    def evaluate(
        self,
        project: dict[str, Any],
        rendering_id: str | None = None,
        *,
        audience_id: str | None = None,
        schedule: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        opts = dict(options or {})
        budget = int(opts.get("budget", 3))
        if budget < 0:
            raise CaseError("negative reasoning budget")
        strict = bool(opts.get("strict", False))
        raw_assume = opts.get("assume", ())
        if raw_assume == "all":
            assume: Any = "all"
        elif isinstance(raw_assume, str):
            assume = [raw_assume]
        else:
            assume = list(raw_assume)
        raw_withhold = opts.get("withhold", ())
        withhold = {raw_withhold} if isinstance(raw_withhold, str) else set(raw_withhold)
        include_trace = bool(opts.get("include_trace", True))
        annotator = opts.get("annotator")
        map_annotator = opts.get("map_annotator")

        rend = get_rendering(project, rendering_id)
        aud = get_audience(project, audience_id, rend)
        case = to_case(project, rend["id"], annotator=annotator, map_annotator=map_annotator, audience_id=aud["id"], schedule=schedule)
        if not case.U or not case.M:
            raise CaseError(f"rendering {rend['id']!r}: scoped-witness.v1 requires domain (U) and correspondence (M)")

        claims, rules = ground.index(case.U)
        all_sources = {e["id"] for e in case.U.get("evidence", [])}
        scoped = {
            x for x, c in (claims | rules).items()
            if c["status"] in {"conditional", "modelled"} or bool(c.get("conditions"))
        }
        assumed = scoped if assume == "all" else set(assume)
        if assumed - scoped:
            raise CaseError(f"unknown assumption key(s): {sorted(assumed - scoped)}")
        if withhold - all_sources:
            raise CaseError(f"unknown evidence key(s): {sorted(withhold - all_sources)}")
        active_sources = all_sources - withhold

        def _denial(rec: dict[str, Any]) -> str | None:
            if rec["status"] not in {"verified", "supported", "modelled", "conditional"}:
                return rec["status"]
            evs = rec.get("evidence", [])
            if not evs or (set(evs) - active_sources):
                return "missing evidence"
            if rec["id"] in scoped and rec["id"] not in assumed:
                return "missing assumption"
            return None

        denied: dict[str, str] = {}
        for cid, c in claims.items():
            if reason := _denial(c):
                denied[cid] = reason
        for rid, r in rules.items():
            if reason := _denial(r):
                denied[rid] = reason
            else:
                bad_deps = sorted(({r["conclusion"]} | set(r["premises"])) & set(denied))
                if bad_deps:
                    denied[rid] = "unavailable certificate: " + ", ".join(bad_deps)

        acts = I.STRICT if strict else I.DISCLOSING
        order_ids, is_custom_order = resolve_schedule(rend, schedule)
        order_arg = order_ids if is_custom_order else None
        at: dict[str, list[str]] = {}
        for m in case.M["map"]:
            if m["act"] in acts:
                anc = disclose.anchor(case, m, order_arg)
                if anc is not None:
                    at.setdefault(anc, []).extend(m.get("u", []))

        def _search(given_set: set[str], offered_set: set[str]) -> tuple[dict[str, int], dict[str, int]]:
            depths = dict.fromkeys(sorted(given_set), 0)
            witnesses: dict[str, int] = {}
            pending = set(offered_set) - set(denied)
            for h in range(1, budget + 1):
                ready = []
                for rid in sorted(pending):
                    r = rules[rid]
                    reqs = set(r["premises"]) | ({r["conclusion"]} if r["type"] != "entails" else set())
                    if reqs <= depths.keys():
                        ready.append(rid)
                if not ready:
                    break
                for rid in ready:
                    witnesses[rid] = h
                    depths.setdefault(rules[rid]["conclusion"], h)
                    pending.remove(rid)
            return depths, witnesses

        frames = [("prior", -1, [*aud.get("claims", []), *aud.get("relations", [])])]
        for idx, uid in enumerate(order_ids):
            pos = idx if is_custom_order else case.position(uid)
            frames.append((uid, pos, at.get(uid, [])))

        given: set[str] = set()
        offered: set[str] = set()
        prev_accepted: set[str] = set()
        prev_witnesses: set[str] = set()
        trace = []
        how_true_events = []

        questions = (case.Q or {}).get("questions", [])
        for unit_id, pos, ids in frames:
            blocked_here: dict[str, str] = {}
            for x in ids:
                if x in denied:
                    blocked_here[x] = denied[x]
                elif x in claims:
                    given.add(x)
                elif x in rules:
                    offered.add(x)
            depths, wits = _search(given, offered)
            accepted = set(depths)
            new_wits = sorted(set(wits) - prev_witnesses)
            # "How true" enrichment: new explanatory witness for a claim ALREADY accepted before this frame
            enriched_known = [
                {"rule": rid, "conclusion": rules[rid]["conclusion"], "kind": rules[rid]["type"], "height": wits[rid]}
                for rid in new_wits
                if rules[rid]["type"] in I.EXPLANATORY and rules[rid]["conclusion"] in prev_accepted
            ]
            if enriched_known:
                how_true_events.append({"unit": unit_id, "pos": pos, "enrichments": enriched_known})

            available = accepted | set(wits)
            q_status = {}
            for q in questions:
                ok = all(
                    any(x in available for x in g) if isinstance(g, list) else g in available
                    for g in q["goal"]
                )
                q_status[q["id"]] = "licensed" if ok else "open"

            trace.append({
                "unit": unit_id,
                "pos": pos,
                "disclosed": sorted(set(ids)),
                "depths": depths,
                "witnesses": wits,
                "new_witnesses": new_wits,
                "blocked": blocked_here,
                "answers": q_status,
            })
            prev_accepted = accepted
            prev_witnesses = set(wits)

        final = trace[-1]
        derived: dict[str, Any] = {
            "budget": budget,
            "strict": strict,
            "assumed": sorted(assumed),
            "withheld": sorted(withhold),
            "scoped_elements": sorted(scoped),
            "answers_charitable": final["answers"] if not strict else {},
            "answers_strict": final["answers"] if strict else {},
            "answers": final["answers"],
            "accepted_claims": sorted(final["depths"]),
            "accessible_witnesses": final["witnesses"],
            "how_true_enrichments": how_true_events,
            "blocked_summary": {k: v for row in trace for k, v in row["blocked"].items()},
            "trace_length": len(trace),
        }
        if include_trace:
            derived["trace"] = trace
        return _make_receipt(
            project,
            rend,
            semantics=self,
            audience_id=aud["id"],
            schedule=schedule,
            options={
                "budget": budget,
                "strict": strict,
                "assume": sorted(assumed),
                "withhold": sorted(withhold),
                "include_trace": include_trace,
                "annotator": annotator,
                "map_annotator": map_annotator,
            },
            derived_quantities=derived,
        )


register(ClosureSemantics())
register(ScopedWitnessSemantics())


# --- Public evaluation & zero-LLM rendering comparison -------------------------------------------


def evaluate_rendering(
    project: dict[str, Any],
    rendering_id: str | None = None,
    *,
    semantics_id: str = "closure.v1",
    audience_id: str | None = None,
    schedule: str | None = None,
    options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    sem = get(semantics_id)
    return sem.evaluate(project, rendering_id, audience_id=audience_id, schedule=schedule, options=options)


def _diff_from_evals(
    project: dict[str, Any],
    eval_a: dict[str, Any],
    eval_b: dict[str, Any],
    rendering_a: str,
    rendering_b: str,
    *,
    schedule_a: str | None = None,
    schedule_b: str | None = None,
) -> dict[str, Any]:
    da, db = eval_a["derived_quantities"], eval_b["derived_quantities"]

    ans_a = da.get("answers_charitable") or da.get("answers") or {}
    ans_b = db.get("answers_charitable") or db.get("answers") or {}
    strict_a = da.get("answers_strict") or {}
    strict_b = db.get("answers_strict") or {}

    all_qs = sorted(set(ans_a) | set(ans_b))
    q_transitions = {
        q: {"from": ans_a.get(q), "to": ans_b.get(q)}
        for q in all_qs
        if ans_a.get(q) != ans_b.get(q)
    }

    exp_a = set((da.get("explained_charitable") or {}).keys())
    exp_b = set((db.get("explained_charitable") or {}).keys())
    riv_a = set(da.get("rivals_live_charitable") or [])
    riv_b = set(db.get("rivals_live_charitable") or [])

    link_a, link_b = da.get("linkage") or {}, db.get("linkage") or {}
    linkage_diff = {
        k: link_b.get(k, 0) - link_a.get(k, 0)
        for k in ("presented", "warranted", "conditional", "counterfeit", "overstated", "implied_false")
        if k in link_a or k in link_b
    }

    # Authorial objectives & preserve_capability check (distinguish regression from pre-existing failure)
    obj_a = {o["id"]: o for o in da.get("objectives", [])}
    obj_b = {o["id"]: o for o in db.get("objectives", [])}
    objective_diff = {
        "newly_satisfied": sorted(oid for oid in obj_b if obj_b[oid]["satisfied"] and not obj_a.get(oid, {}).get("satisfied")),
        "regressed": sorted(oid for oid in obj_b if not obj_b[oid]["satisfied"] and obj_a.get(oid, {}).get("satisfied")),
        "preserved_capability_regressed": sorted(
            oid for oid in obj_b
            if obj_b[oid]["kind"] == "preserve_capability"
            and obj_a.get(oid, {}).get("satisfied")
            and not obj_b[oid]["satisfied"]
        ),
        "preserved_capability_unsatisfied": sorted(
            oid for oid in obj_b
            if obj_b[oid]["kind"] == "preserve_capability" and not obj_b[oid]["satisfied"]
        ),
        "still_unsatisfied": sorted(oid for oid in obj_b if not obj_b[oid]["satisfied"] and not obj_a.get(oid, {}).get("satisfied")),
    }

    # Cross-scene comparison (if present)
    cs_a, cs_b = da.get("cross_scene") or {}, db.get("cross_scene") or {}
    cross_scene_diff = {}
    if cs_a.get("count") or cs_b.get("count"):
        cross_scene_diff = {
            "forward_delta": cs_b.get("forward_count", 0) - cs_a.get("forward_count", 0),
            "inverted_delta": cs_b.get("inverted_count", 0) - cs_a.get("inverted_count", 0),
            "median_lag_s_a": cs_a.get("median_lag_s"),
            "median_lag_s_b": cs_b.get("median_lag_s"),
        }

    # Witness enrichment diff (for scoped-witness.v1 or witness-aware plugins)
    wit_diff = {}
    if "accessible_witnesses" in da or "accessible_witnesses" in db:
        wa = set((da.get("accessible_witnesses") or {}).keys())
        wb = set((db.get("accessible_witnesses") or {}).keys())
        wit_diff = {
            "gained_witnesses": sorted(wb - wa),
            "lost_witnesses": sorted(wa - wb),
            "how_true_count_a": len(da.get("how_true_enrichments", [])),
            "how_true_count_b": len(db.get("how_true_enrichments", [])),
        }

    return {
        "schema_version": ANALYSIS_VERSION,
        "derived": True,
        "kind": "rendering_comparison",
        "project_id": project["project"]["id"],
        "project_digest": canonical_hash(project),
        "semantics": eval_a["semantics"],
        "from_rendering": rendering_a,
        "to_rendering": rendering_b,
        "from_schedule": schedule_a or "order",
        "to_schedule": schedule_b or "order",
        "audience_id": eval_a["audience_id"],
        "graphs": {"from": eval_a.get("graphs", []), "to": eval_b.get("graphs", [])},
        "derived_quantities": {
            "questions": {
                "gained": sorted(q for q in all_qs if ans_b.get(q) == "licensed" and ans_a.get(q) != "licensed"),
                "lost": sorted(q for q in all_qs if ans_a.get(q) == "licensed" and ans_b.get(q) != "licensed"),
                "newly_misled": sorted(q for q in all_qs if ans_b.get(q) in ("misled", "conflicted") and ans_a.get(q) not in ("misled", "conflicted")),
                "resolved_misled": sorted(q for q in all_qs if ans_a.get(q) in ("misled", "conflicted") and ans_b.get(q) not in ("misled", "conflicted")),
                "still_open": sorted(q for q in all_qs if ans_b.get(q) == "open"),
                "still_implicit": sorted(q for q in all_qs if ans_b.get(q) == "licensed" and strict_b.get(q) == "open"),
                "transitions": q_transitions,
            },
            "explanations": {
                "gained": sorted(exp_b - exp_a),
                "lost": sorted(exp_a - exp_b),
                "retro_delta": (db.get("manifest") or {}).get("retro", 0) - (da.get("manifest") or {}).get("retro", 0),
            },
            "rivals": {
                "newly_excluded": sorted(riv_a - riv_b),
                "reopened": sorted(riv_b - riv_a),
                "still_live": sorted(riv_b),
            },
            "linkage_diff": linkage_diff,
            "objective_diff": objective_diff,
            "cross_scene_diff": cross_scene_diff,
            "witness_diff": wit_diff,
            "summary_a": da.get("manifest") or {"accepted": len(da.get("accepted_claims", [])), "witnesses": len(da.get("accessible_witnesses", {}))},
            "summary_b": db.get("manifest") or {"accepted": len(db.get("accepted_claims", [])), "witnesses": len(db.get("accessible_witnesses", {}))},
        },
        "epistemic_limits": EPISTEMIC_LIMITS,
    }


def compare_renderings(
    project: dict[str, Any],
    rendering_a: str,
    rendering_b: str,
    *,
    semantics_id: str = "closure.v1",
    audience_id: str | None = None,
    schedule_a: str | None = None,
    schedule_b: str | None = None,
    options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically compare two renderings (or two schedules of one rendering) with zero LLM calls."""
    eval_a = evaluate_rendering(
        project, rendering_a, semantics_id=semantics_id, audience_id=audience_id, schedule=schedule_a, options=options
    )
    eval_b = evaluate_rendering(
        project, rendering_b, semantics_id=semantics_id, audience_id=audience_id, schedule=schedule_b, options=options
    )
    return _diff_from_evals(
        project, eval_a, eval_b, rendering_a, rendering_b, schedule_a=schedule_a, schedule_b=schedule_b
    )


def compare_sequence(
    project: dict[str, Any],
    rendering_ids: list[str] | None = None,
    *,
    semantics_id: str = "closure.v1",
    audience_id: str | None = None,
    options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically evaluate and step-compare a sequence of renderings in one project."""
    rids = list(rendering_ids or [r["id"] for r in project.get("renderings", [])])
    if not rids:
        raise CaseError("no renderings to compare")
    evals = {
        rid: evaluate_rendering(project, rid, semantics_id=semantics_id, audience_id=audience_id, options=options)
        for rid in rids
    }
    steps = [
        _diff_from_evals(project, evals[a], evals[b], a, b)
        for a, b in zip(rids, rids[1:])
    ]
    rows = []
    for rid in rids:
        dq = evals[rid]["derived_quantities"]
        man = dq.get("manifest") or {}
        lnk = dq.get("linkage") or {}
        rows.append({
            "rendering": rid,
            "edus": evals[rid]["annotated_evidence"]["edus_count"],
            "licensed": man.get("licensed"),
            "licensed_strict": man.get("licensed_strict"),
            "misled": man.get("misled"),
            "explained": man.get("explained"),
            "counterfeit": lnk.get("counterfeit"),
            "overstated": lnk.get("overstated"),
            "objectives_passed": sum(1 for o in dq.get("objectives", []) if o["satisfied"]),
            "objectives_total": len(dq.get("objectives", [])),
        })
    return {
        "schema_version": ANALYSIS_VERSION,
        "derived": True,
        "kind": "sequence_comparison",
        "project_id": project["project"]["id"],
        "project_digest": canonical_hash(project),
        "semantics": evals[rids[0]]["semantics"],
        "renderings": rids,
        "graphs": {rid: evals[rid].get("graphs", []) for rid in rids},
        "matrix": rows,
        "steps": [
            {
                "from": s["from_rendering"],
                "to": s["to_rendering"],
                **s["derived_quantities"],
            }
            for s in steps
        ],
        "epistemic_limits": EPISTEMIC_LIMITS,
    }
