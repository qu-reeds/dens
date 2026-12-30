#!/usr/bin/env python3
"""Reproducibly build and benchmark the two-scale `dens.project.v1` example projects:

  1. `projects/mibz2-post9/` — the 9-version mibz2 Post 9 social-post drafting sequence
     (plus `projects/mibz2-time/` — the 3-version Post 14 sequence), with executable witnesses,
     authorial objectives, deterministic zero-LLM rendering diffs, and a full pipeline run.
  2. `projects/bp3-s01e05/` — complete Blue Planet III S01E05 ("The Deep", 59m 48s, all 22 scenes),
     combining full-episode timed segmentation and machine DM detection (run inside $DENS_CORPUS),
     the fully adjudicated eRST/U/M/Q skate nursery scene (e05s14), episode-wide sequence layers,
     11 cross-scene links, an alternative disclosure schedule, and strict protected-text redaction.

Protected source text, private pipeline workspaces, and text sidecars are confined strictly to
`$DENS_CORPUS/projects/bp3-s01e05/`. Public outputs in `projects/` contain zero protected text.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dens import agree, artifact, pipeline, redact, semantics, sequences
from dens.model import read, sha

DETERMINISTIC_TS = "2026-12-30T12:00:00Z"


def _rss_kb() -> int:
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def _write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(artifact.canonical_dumps(obj), encoding="utf-8")
    return path


def build_mibz2_post9() -> dict:
    """Build projects/mibz2-post9/ from cases/mibz2-post9 + executable pipeline verification."""
    t0 = time.perf_counter()
    out_dir = ROOT / "projects/mibz2-post9"
    proj = artifact.migrate_case(ROOT / "cases/mibz2-post9", project_id="mibz2-post9")

    # Canonical drafting order and explicit revision lineage
    order = ["v050", "v051b", "v053", "v054", "v056", "v058", "v060", "v062", "posted-with-film"]
    by_id = {r["id"]: r for r in proj["renderings"]}
    ordered = []
    for prev_id, rid in zip([None, *order[:-1]], order):
        r = by_id[rid]
        r["parent_rendering_id"] = prev_id
        ordered.append(r)
    proj["renderings"] = ordered
    proj["project"]["title"] = "mibz2 Post 9: First-return words drafting sequence"
    proj["project"]["description"] = (
        "Nine successive renderings of post 9 in the mibz2 explanatory film thread (v050 through "
        "posted-with-film), sharing one grounded domain account, executable witness, frozen questions, "
        "and authorial objectives."
    )
    proj["project"]["tags"] = ["software", "social-post-sequence", "mibz2"]

    # Add authorial objectives via incremental update API
    ops = [
        {
            "op": "upsert_objective",
            "objective": {
                "id": "obj_no_false_packing_link",
                "kind": "avoid_misleading",
                "description": "Do not present 32-bit packing as what enables a hop to write a whole word.",
                "audience_ref": "thread-reader",
                "targets": {"forbid": ["X_enable", "X_need", "w_need"]},
                "mode": "charitable",
                "priority": "required",
            },
        },
        {
            "op": "upsert_objective",
            "objective": {
                "id": "obj_explain_packing_cache",
                "kind": "answer_question",
                "description": "Make the documented reason for packing (cache footprint / waiting less) derivable.",
                "audience_ref": "thread-reader",
                "targets": {"questions": ["q_pack", "q_wait"]},
                "mode": "charitable",
                "priority": "required",
            },
        },
        {
            "op": "upsert_objective",
            "objective": {
                "id": "obj_preserve_hop_reason",
                "kind": "preserve_capability",
                "description": "Preserve why one hop writes a whole word across revisions.",
                "audience_ref": "thread-reader",
                "targets": {"questions": ["q_hop"]},
                "mode": "charitable",
                "priority": "preferred",
            },
        },
        {
            "op": "upsert_objective",
            "objective": {
                "id": "obj_exclude_false_rival",
                "kind": "distinguish_rivals",
                "description": "Exclude the rival belief that packing is what enables whole-word hops.",
                "audience_ref": "thread-reader",
                "targets": {"rivals": ["v_enable"]},
                "mode": "charitable",
                "priority": "preferred",
            },
        },
    ]
    proj = artifact.apply_update(
        proj,
        ops,
        actor_kind="tool",
        actor_id="projects/build_examples.py",
        notes="Attach revision lineage and authorial objectives for the mibz2-post9 drafting sequence.",
        timestamp=DETERMINISTIC_TS,
    )
    errs = artifact.validate_project(proj, strict=True)
    assert errs == [], f"mibz2-post9 validation errors: {errs}"
    artifact.save_project(out_dir / "project.json", proj)

    # Deterministic analyses & zero-LLM comparisons
    t_an = time.perf_counter()
    seq_comp = semantics.compare_sequence(proj, order, semantics_id="closure.v1")
    diff_53_62 = semantics.compare_renderings(proj, "v053", "v062", semantics_id="closure.v1")
    diff_62_posted = semantics.compare_renderings(proj, "v062", "posted-with-film", semantics_id="closure.v1")
    sw_v062 = semantics.evaluate_rendering(proj, "v062", semantics_id="scoped-witness.v1", options={"assume": "all"})
    t_an_ms = (time.perf_counter() - t_an) * 1000.0

    _write_json(out_dir / "sequence_comparison.json", seq_comp)
    _write_json(out_dir / "diff_v053_to_v062.json", diff_53_62)
    _write_json(out_dir / "diff_v062_to_posted.json", diff_62_posted)
    _write_json(out_dir / "analysis_v062_scoped_witness.json", sw_v062)

    # Execute full end-to-end pipeline on raw prose of v062 in a temporary workspace to prove repeatability
    t_pipe = time.perf_counter()
    v062_case = ROOT / "cases/mibz2-post9/v062"
    v062_meta = read(v062_case / "case.json")
    raw_prose = " ".join(u["text"] for u in v062_meta["units"])
    edus_text = "\n".join(u["text"] for u in v062_meta["units"]) + "\n"
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        src_file = tdp / "v062.txt"
        edus_file = tdp / "v062.edus.txt"
        src_file.write_text(raw_prose, encoding="utf-8")
        edus_file.write_text(edus_text, encoding="utf-8")
        ws = tdp / "ws"
        pipeline.init_workspace(
            ws,
            project_id="mibz2-v062-pipe",
            title="Post 9, message 062 (pipeline run)",
            source_path=src_file,
            source_kind="prose_file",
            repo="lmmx/mibz2",
            commit="cd9d5c51fcde14a1a34f096ae3f1b96729369d67",
            rel_path="research/explainer-film/SOCIAL-DRAFTING.md",
            rendering_id="v062",
            medium="social_post",
            situation=v062_meta.get("situation", ""),
            edus_file=edus_file,
            timestamp=DETERMINISTIC_TS,
        )
        md = pipeline.run_machine_draft(ws, timestamp=DETERMINISTIC_TS)
        pipeline.build_packet(ws, "discourse", timestamp=DETERMINISTIC_TS)
        pipeline.ingest_stage(
            ws, "discourse", v062_case / "D.a.json", annotator="a", actor_kind="model",
            actor_id="pilot_annotator_a", blind_to=("U", "Q", "D.b"), timestamp=DETERMINISTIC_TS,
        )
        pipeline.ingest_stage(
            ws, "discourse", v062_case / "D.b.json", annotator="b", actor_kind="model",
            actor_id="pilot_annotator_b", blind_to=("U", "Q", "D.a"), timestamp=DETERMINISTIC_TS,
        )
        d_agree = pipeline.score_agreement(ws, "discourse", "a", "b", timestamp=DETERMINISTIC_TS)
        pipeline.ingest_stage(
            ws, "discourse", v062_case / "D.json", annotator="adjudicated", actor_kind="adjudicated",
            actor_id="pilot_adjudication", timestamp=DETERMINISTIC_TS,
        )
        pipeline.ingest_stage(
            ws,
            "domain",
            {
                "completeness": "adjudicated",
                "U": read(ROOT / "cases/mibz2-post9/U.json"),
                "Q": read(ROOT / "cases/mibz2-post9/Q.json"),
                "audience": read(ROOT / "cases/mibz2-post9/audience.json"),
            },
            annotator="ground",
            actor_kind="human",
            actor_id="pilot_grounding",
            timestamp=DETERMINISTIC_TS,
        )
        pipeline.build_packet(ws, "map", timestamp=DETERMINISTIC_TS)
        pipeline.ingest_stage(ws, "map", v062_case / "M.a.json", annotator="a", actor_kind="model", actor_id="pilot_map_a", timestamp=DETERMINISTIC_TS)
        pipeline.ingest_stage(ws, "map", v062_case / "M.b.json", annotator="b", actor_kind="model", actor_id="pilot_map_b", timestamp=DETERMINISTIC_TS)
        m_agree = pipeline.score_agreement(ws, "map", "a", "b", timestamp=DETERMINISTIC_TS)
        pipeline.ingest_stage(ws, "map", v062_case / "M.json", annotator="adjudicated", actor_kind="adjudicated", actor_id="pilot_map_adj", timestamp=DETERMINISTIC_TS)
        pipe_proj = pipeline.assemble_project(ws, timestamp=DETERMINISTIC_TS)
        pipe_analysis = pipeline.analyze_workspace(ws, semantics_id="closure.v1", timestamp=DETERMINISTIC_TS)
        pipe_status = pipeline.workspace_status(ws)
    t_pipe_ms = (time.perf_counter() - t_pipe) * 1000.0

    # Verify pipeline output matches migrated v062 analysis identically
    mig_v062 = semantics.evaluate_rendering(proj, "v062", semantics_id="closure.v1")
    assert pipe_analysis["derived_quantities"]["manifest"] == mig_v062["derived_quantities"]["manifest"]
    assert pipe_analysis["derived_quantities"]["linkage"] == mig_v062["derived_quantities"]["linkage"]
    assert pipe_analysis["derived_quantities"]["answers_charitable"] == mig_v062["derived_quantities"]["answers_charitable"]

    benchmark = {
        "project_id": "mibz2-post9",
        "project_digest": artifact.canonical_hash(proj),
        "project_bytes": (out_dir / "project.json").stat().st_size,
        "renderings": len(proj["renderings"]),
        "total_units": sum(len(r["units"]) for r in proj["renderings"]),
        "pipeline_v062": {
            "stages_persisted": len(pipe_status["stages"]),
            "machine_candidate_dms": md["total_dms"],
            "discourse_agreement_fine_f1": d_agree["metrics"]["fine"]["F"],
            "map_agreement_kappa": m_agree["metrics"]["available"]["kappa"],
            "matches_migrated_analysis": True,
        },
    }
    _write_json(out_dir / "benchmark.json", benchmark)
    return {
        **benchmark,
        "runtime": {
            "pipeline_v062_ms": round(t_pipe_ms, 2),
            "zero_llm_comparison_ms": round(t_an_ms, 2),
            "total_build_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "peak_rss_kb": _rss_kb(),
        },
    }


def build_mibz2_time() -> dict:
    """Build projects/mibz2-time/ from cases/mibz2-time (3 renderings of post 14)."""
    t0 = time.perf_counter()
    out_dir = ROOT / "projects/mibz2-time"
    proj = artifact.migrate_case(ROOT / "cases/mibz2-time", project_id="mibz2-time")
    order = ["first", "rejected", "last"]
    by_id = {r["id"]: r for r in proj["renderings"]}
    proj["renderings"] = [by_id[rid] for rid in order]
    proj["renderings"][1]["parent_rendering_id"] = "first"
    proj["renderings"][2]["parent_rendering_id"] = "first"
    proj["project"]["title"] = "mibz2 Post 14: Where the time goes drafting sequence"
    proj["project"]["tags"] = ["software", "social-post-sequence", "mibz2"]
    assert artifact.validate_project(proj, strict=True) == []
    artifact.save_project(out_dir / "project.json", proj)
    seq_comp = semantics.compare_sequence(proj, order, semantics_id="closure.v1")
    _write_json(out_dir / "sequence_comparison.json", seq_comp)
    return {
        "project_id": "mibz2-time",
        "project_digest": artifact.canonical_hash(proj),
        "renderings": len(proj["renderings"]),
        "total_build_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _find_unit_at_time(scene_units: list[dict], target_t: float | None) -> str | None:
    if not scene_units:
        return None
    if target_t is None:
        return scene_units[0]["id"]
    # Closest unit whose start time is at or near target_t
    best = min(
        scene_units,
        key=lambda u: abs(((u.get("timecode") or {}).get("t_start") or 0.0) - target_t),
    )
    return best["id"]


def build_bp3_s01e05(corpus_dir: Path) -> dict:
    """Build complete Blue Planet III S01E05 ("The Deep") episode project with cross-scene links.

    All protected source material and full-text intermediate stages remain strictly inside
    `corpus_dir / 'projects/bp3-s01e05'`. Only the redacted text-free artifact and deterministic
    analysis receipts are written into public `projects/bp3-s01e05/`.
    """
    t0 = time.perf_counter()
    srt_path = corpus_dir / "blue-planet-iii/s01e05.en.srt"
    if not srt_path.exists():
        raise FileNotFoundError(f"protected corpus SRT not found: {srt_path}")

    private_ws = corpus_dir / "projects/bp3-s01e05/workspace"
    import shutil
    if private_ws.exists():
        shutil.rmtree(private_ws)
    private_sidecar = corpus_dir / "projects/bp3-s01e05/private-text.json"
    public_dir = ROOT / "projects/bp3-s01e05"

    seq_a_path = ROOT / "series/blue-planet-iii/s01e05.a.json"
    seq_b_path = ROOT / "series/blue-planet-iii/s01e05.b.json"
    seq_a = read(seq_a_path)
    seq_b = read(seq_b_path)
    seq_agreement = sequences.compare(seq_a, seq_b)

    # Load adjudicated skate nursery scene (e05s14) and verify hashes against private SRT if available
    skate_dir = ROOT / "cases/bp3-e05-skate"
    skate_case = read(skate_dir / "case.json")
    skate_u = read(skate_dir / "U.json")
    skate_q = read(skate_dir / "Q.json")
    skate_aud = read(skate_dir / "audience.json")
    skate_d = read(skate_dir / "D.json")
    skate_da = read(skate_dir / "D.a.json")
    skate_db = read(skate_dir / "D.b.json")
    skate_m = read(skate_dir / "M.json")
    skate_ma = read(skate_dir / "M.a.json")
    skate_mb = read(skate_dir / "M.b.json")

    # Stage 0 & Stage 1 inside private corpus workspace
    pipeline.init_workspace(
        private_ws,
        project_id="bp3-s01e05",
        title="Blue Planet III S01E05: The Deep (complete episode)",
        source_path=srt_path,
        source_kind="subtitle_srt",
        protected=True,
        repo="qu-reeds/dens-corpus",
        commit="a692caa017bbb83472329ed9785bbc4d1f8ce8fe",
        rel_path="blue-planet-iii/s01e05.en.srt",
        rendering_id="broadcast",
        medium="documentary_episode",
        situation=(
            "Complete 59m 48s narration and interview subtitle track for Blue Planet III S01E05 "
            "('The Deep') across all 22 broadcast sequences. Protected text is confined to "
            "qu-reeds/dens-corpus; scene e05s14 carries full dual-annotated eRST/U/M/Q grounding "
            "and scenes e05s01-e05s22 carry episode-wide timed units, machine DM counts, "
            "dual-annotated sequence structures and cross-scene links."
        ),
        scenes_file=seq_a_path,
        scene_overrides={"e05s14": {"units": skate_case["units"], "annotation_depth": "full_erst"}},
        timestamp=DETERMINISTIC_TS,
    )

    # Stage 2: Justified machine pre-annotation (GUM DM lexicon over all timed EDUs in private corpus)
    md = pipeline.run_machine_draft(private_ws, timestamp=DETERMINISTIC_TS)

    # Stage 3a: Ingest dual-annotated + adjudicated eRST discourse for scene e05s14 (remapping unit IDs)
    def _remap_d_units(raw_d: dict, prefix: str) -> dict:
        d = copy.deepcopy(raw_d)
        for s in d.get("signals", []):
            if s.get("edu"):
                s["edu"] = f"{prefix}_{s['edu']}"
        return d

    pipeline.ingest_stage(
        private_ws, "discourse", _remap_d_units(skate_da, "e05s14"),
        annotator="a", scene_id="e05s14", actor_kind="model", actor_id="pilot_annotator_a",
        blind_to=("U", "Q", "D.b"), timestamp=DETERMINISTIC_TS,
    )
    pipeline.ingest_stage(
        private_ws, "discourse", _remap_d_units(skate_db, "e05s14"),
        annotator="b", scene_id="e05s14", actor_kind="model", actor_id="pilot_annotator_b",
        blind_to=("U", "Q", "D.a"), timestamp=DETERMINISTIC_TS,
    )
    skate_d_agree = pipeline.score_agreement(private_ws, "discourse", "a", "b", scene_id="e05s14", timestamp=DETERMINISTIC_TS)
    pipeline.ingest_stage(
        private_ws, "discourse", _remap_d_units(skate_d, "e05s14"),
        annotator="adjudicated", scene_id="e05s14", actor_kind="adjudicated", actor_id="pilot_adjudication",
        timestamp=DETERMINISTIC_TS,
    )

    # Stage 3b: Episode-wide domain model U combining:
    #   - Full peer-reviewed U from e05s14 (cases/bp3-e05-skate)
    #   - Explicitly tentative/hypothesis episode-level claims & relations from public series/s01e05.{a,b}.json
    #     (honestly distinguishing literature-grounded e05s14 from narration-only episode framing!)
    ep_u = copy.deepcopy(skate_u)
    ep_u["evidence"].append({
        "id": "ev_ep_seq",
        "kind": "document",
        "source": "series/blue-planet-iii/s01e05.a.json; series/blue-planet-iii/s01e05.b.json",
        "anchor": "sequences e05s01..e05s22 (dual-annotated sequence inventories)",
        "supports": "episode-wide sequence framing, timing, and stated narration claims",
        "limits": "narration summary only; claims resting solely on ev_ep_seq are marked hypothesis/tentative until grounded in primary papers",
    })
    ep_claims = [
        {"id": "ep_vert_mig", "gloss": "many deep-sea animals migrate upwards at night to feed in upper waters", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_argonaut_night", "gloss": "a female argonaut uses salps and jellyfish to ascend towards shallow spawning waters at night", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_bts_night_dive", "gloss": "filming argonauts requires open-ocean night diving by the crew", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_biolum", "gloss": "many deep-sea animals produce living light used for signalling, defence, or luring", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_starfish_eyes", "gloss": "the Death Star starfish uses simple arm-tip eyes to detect living light while stalking prey in near-freezing water", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_ooze_plain", "gloss": "much of the abyssal floor is an apparently uniform expanse of accumulated ooze", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_rule_microhabitat", "gloss": "small local anomalies in rock, current, food, or heat create concentrated oases of deep-sea life", "kind": "fact", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_mud_volcano_rock", "gloss": "methane-consuming microbes at an Arctic mud volcano precipitate solid rock that provides a foothold in soft ooze", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_ridge_mountains", "gloss": "undersea mountains and the Mid-Atlantic Ridge scale up rocky habitat across the deep seafloor", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_deep_coral_nutrients", "gloss": "meeting deep currents supply drifting nutrients that let cold-water corals thrive without sunlight", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_coral_spawn_mystery", "gloss": "deep-sea corals synchronise spawning in total darkness where moonlight cannot serve as a timing cue", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_mining_pressure", "gloss": "industrial demand for metals drives deep-sea mining trials over fragile deep habitats", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
        {"id": "ep_vent_ecosystem", "gloss": "hydrothermal vents combine mineral-rich heat, chemosynthetic food and firm chimney rock to sustain dense communities", "kind": "observation", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"]},
    ]
    ep_u["claims"].extend(ep_claims)

    ep_relations = [
        {"id": "E_argonaut_bts", "type": "constrains", "premises": ["ep_vert_mig", "ep_argonaut_night"], "conclusion": "ep_bts_night_dive", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "argonauts rising only after dark requires filming them on night blackwater dives"},
        {"id": "E_biolum_starfish", "type": "enables", "premises": ["ep_biolum"], "conclusion": "ep_starfish_eyes", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "widespread bioluminescence makes light-detecting arm-tip eyes useful in the dark deep"},
        {"id": "E_ooze_rule", "type": "contrasts", "premises": ["ep_ooze_plain"], "conclusion": "ep_rule_microhabitat", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "against a uniform ooze plain, small local differences concentrate life"},
        {"id": "E_rule_mud", "type": "enables", "premises": ["ep_rule_microhabitat", "ep_mud_volcano_rock"], "conclusion": "ep_ridge_mountains", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "hard-substrate footholds seen at a mud volcano scale up along undersea ridges"},
        {"id": "E_rule_coral", "type": "enables", "premises": ["ep_rule_microhabitat"], "conclusion": "ep_deep_coral_nutrients", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "local flow anomalies deliver food where sunlight cannot reach"},
        {"id": "E_coral_light_spawn", "type": "contrasts", "premises": ["ep_deep_coral_nutrients"], "conclusion": "ep_coral_spawn_mystery", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "absence of light is overcome for feeding via currents, but leaves the spawning cue unresolved"},
        {"id": "E_rule_vents", "type": "enables", "premises": ["ep_rule_microhabitat", "ep_ridge_mountains"], "conclusion": "ep_vent_ecosystem", "status": "hypothesis", "uncertainty": "tentative", "evidence": ["ev_ep_seq"], "gloss": "hydrothermal vents unite rock, warmth and chemical energy into the episode's culminating oasis"},
    ]
    ep_u["relations"].extend(ep_relations)

    # Typed empirical witness for e05s14
    ep_witnesses = [
        {
            "id": "wit_bp3_e05_skate_preprint",
            "kind": "empirical_source",
            "status": "modelled",
            "title": "Du Preez et al. (2026) skate nursery preprint + Hoff (2008) incubation model",
            "source_ref": None,
            "evidence": ["ev_pre", "ev_hoff", "ev_gal", "ev_oct"],
            "supports_u": ["s_usual", "s_many", "s_warm", "s_vent", "s_half", "T_warm", "T_half", "T_site", "T_fig"],
            "refutes_u": [],
            "scope": ["T_site", "T_many", "T_half", "T_fig", "T_oxy"],
            "conditions": "Preprint shares a co-author with the BBC NHU; incubation halving uses Hoff's equation fitted to another skate species.",
            "checks": {},
            "facts": {"egg_case_estimate_millions": 1.84, "estimate_sd_millions": 3.23, "vent_warming_c": 1.0},
            "command": None,
            "provenance_refs": [],
            "extensions": {},
        }
    ]

    # Questions: preserve all 9 frozen e05s14 questions + 2 episode-scale questions
    ep_q = copy.deepcopy(skate_q)
    ep_q["questions"].extend([
        {
            "id": "q_ep_rule_vents",
            "text": "How does the episode's general seabed rule connect the mud volcano, underwater ridges and hydrothermal vents?",
            "kind": "why",
            "goal": ["E_rule_vents"],
            "wrong": [],
            "answer": "Local anomalies of rock, flow, heat and chemical food turn an otherwise uniform ooze plain into dense oases, culminating in hydrothermal vents.",
        },
        {
            "id": "q_ep_bts_night",
            "text": "Why did the behind-the-scenes dive team have to work in open ocean at night to film argonauts?",
            "kind": "why",
            "goal": ["E_argonaut_bts"],
            "wrong": [],
            "answer": "Because argonauts participate in nightly vertical migration and rise towards shallow water only after dark.",
        },
    ])

    ep_objectives = [
        {
            "id": "obj_skate_retro_reveal",
            "kind": "delayed_reveal",
            "description": "Show the skate's climb and nursery before revealing the geothermal incubation account.",
            "audience_ref": "viewer",
            "targets": {"claims": ["s_used", "s_many"]},
            "mode": "charitable",
            "min_retro_lag": 30.0,
            "priority": "required",
        },
        {
            "id": "obj_skate_qualify_model",
            "kind": "qualify_scope",
            "description": "Check whether conditional/modelled skate links are presented with appropriate hedging.",
            "audience_ref": "viewer",
            "targets": {"relations": ["T_half", "T_site", "T_fig"]},
            "mode": "charitable",
            "priority": "preferred",
        },
        {
            "id": "obj_skate_no_overclaim",
            "kind": "avoid_misleading",
            "description": "Check whether the skate sequence avoids implying warmth is the sole proven cause.",
            "audience_ref": "viewer",
            "targets": {"questions": ["q_sure"], "forbid": ["w_only"]},
            "mode": "charitable",
            "priority": "preferred",
        },
    ]

    pipeline.ingest_stage(
        private_ws,
        "domain",
        {
            "completeness": "partial",
            "U": ep_u,
            "Q": ep_q,
            "audience": skate_aud,
            "witnesses": ep_witnesses,
            "objectives": ep_objectives,
        },
        annotator="ground",
        actor_kind="adjudicated",
        actor_id="episode_grounding",
        notes="Combines literature-grounded e05s14 domain with explicitly tentative/hypothesis episode-wide framing from series/s01e05.{a,b}.json.",
        timestamp=DETERMINISTIC_TS,
    )

    # Stage 3c: Map e05s14 (exact remapped M.a / M.b / adjudicated M) + episode-level scene anchors
    u_stage = read(private_ws / "stages/01_units.json")
    units_by_scene: dict[str, list[dict]] = {}
    for u in u_stage["units"]:
        units_by_scene.setdefault(u["scene_id"], []).append(u)
    scenes_by_id = {s["id"]: s for s in u_stage["scenes"]}

    def _remap_m(raw_m: dict, prefix: str) -> dict:
        m = copy.deepcopy(raw_m)
        m.pop("graph", None)  # the record names the case's own D.json; here the graph is named at ingest
        for entry in m.get("map", []):
            if entry.get("at"):
                entry["at"] = [f"{prefix}_{uid}" for uid in entry["at"]]
        return m

    ep_m_adj = _remap_m(skate_m, "e05s14")
    # Append scene-level disclosures for the non-skate episode claims/relations at their verified puzzle/mechanism times
    def _sc_unit(sid: str, which: str = "mechanism") -> str:
        sc = scenes_by_id[sid]
        t = sc.get("mechanism_t") if which == "mechanism" else sc.get("puzzle_t")
        if t is None:
            t = sc.get("t_start")
        return _find_unit_at_time(units_by_scene[sid], t)

    ep_extra_map = [
        {"id": "ep_m01", "at": [_sc_unit("e05s03", "mechanism")], "act": "states", "u": ["ep_vert_mig"]},
        {"id": "ep_m02", "at": [_sc_unit("e05s04", "mechanism")], "act": "states", "u": ["ep_argonaut_night"]},
        {"id": "ep_m03", "at": [_sc_unit("e05s05", "mechanism")], "act": "states", "u": ["ep_biolum"]},
        {"id": "ep_m04", "at": [_sc_unit("e05s09", "mechanism")], "act": "states", "u": ["ep_ooze_plain"]},
        {"id": "ep_m05", "at": [_sc_unit("e05s10", "mechanism")], "act": "states", "u": ["ep_rule_microhabitat", "E_ooze_rule"]},
        {"id": "ep_m06", "at": [_sc_unit("e05s11", "mechanism")], "act": "states", "u": ["ep_mud_volcano_rock"]},
        {"id": "ep_m07", "at": [_sc_unit("e05s12", "mechanism")], "act": "states", "u": ["ep_starfish_eyes"]},
        {"id": "ep_m08", "at": [_sc_unit("e05s05", "mechanism"), _sc_unit("e05s12", "mechanism")], "act": "implies", "u": ["E_biolum_starfish"], "note": "cross-scene link from midwater bioluminescence to benthic predator vision"},
        {"id": "ep_m09", "at": [_sc_unit("e05s13", "mechanism")], "act": "states", "u": ["ep_ridge_mountains", "E_rule_mud"]},
        {"id": "ep_m10", "at": [_sc_unit("e05s15", "mechanism")], "act": "states", "u": ["ep_deep_coral_nutrients", "E_rule_coral"]},
        {"id": "ep_m11", "at": [_sc_unit("e05s16", "puzzle")], "act": "states", "u": ["ep_coral_spawn_mystery", "E_coral_light_spawn"]},
        {"id": "ep_m12", "at": [_sc_unit("e05s18", "mechanism")], "act": "states", "u": ["ep_mining_pressure"]},
        {"id": "ep_m13", "at": [_sc_unit("e05s19", "mechanism")], "act": "states", "u": ["ep_vent_ecosystem", "E_rule_vents"]},
        {"id": "ep_m14", "at": [_sc_unit("e05s21", "puzzle")], "act": "states", "u": ["ep_bts_night_dive", "E_argonaut_bts"]},
    ]
    ep_m_adj["map"].extend(ep_extra_map)

    pipeline.ingest_stage(private_ws, "map", _remap_m(skate_ma, "e05s14"), annotator="a", graph="adjudicated", actor_kind="model", actor_id="pilot_map_a", timestamp=DETERMINISTIC_TS)
    pipeline.ingest_stage(private_ws, "map", _remap_m(skate_mb, "e05s14"), annotator="b", graph="adjudicated", actor_kind="model", actor_id="pilot_map_b", timestamp=DETERMINISTIC_TS)
    skate_m_agree = pipeline.score_agreement(private_ws, "map", "a", "b", timestamp=DETERMINISTIC_TS)
    pipeline.ingest_stage(private_ws, "map", ep_m_adj, annotator="adjudicated", graph="adjudicated", actor_kind="adjudicated", actor_id="episode_map_adjudication", timestamp=DETERMINISTIC_TS)

    # Cross-scene links across the full 59m 48s episode
    cross_links = [
        {
            "id": "xl_vert_to_argonaut",
            "kind": "instantiation",
            "from_scene": "e05s03",
            "to_scene": "e05s04",
            "from_units": [_sc_unit("e05s03", "mechanism")],
            "to_units": [_sc_unit("e05s04", "puzzle")],
            "u_refs": ["ep_vert_mig", "ep_argonaut_night"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "The general nightly vertical migration introduces the setting for the female argonaut's ascent.",
        },
        {
            "id": "xl_argonaut_to_bts",
            "kind": "callback",
            "from_scene": "e05s04",
            "to_scene": "e05s21",
            "from_units": [_sc_unit("e05s04", "mechanism")],
            "to_units": [_sc_unit("e05s21", "puzzle")],
            "u_refs": ["ep_argonaut_night", "ep_bts_night_dive", "E_argonaut_bts"],
            "signal_basis": "lexical_repetition",
            "uncertainty": "certain",
            "note": "Behind-the-scenes night diving directly revisits the argonaut migration established 40+ minutes earlier.",
        },
        {
            "id": "xl_biolum_to_starfish",
            "kind": "premise_setup",
            "from_scene": "e05s05",
            "to_scene": "e05s12",
            "from_units": [_sc_unit("e05s05", "mechanism")],
            "to_units": [_sc_unit("e05s12", "mechanism")],
            "u_refs": ["ep_biolum", "ep_starfish_eyes", "E_biolum_starfish"],
            "signal_basis": "lexical_repetition",
            "uncertainty": "certain",
            "note": "Midwater bioluminescence sets up why simple light-detecting eyes on a deep benthic starfish are functional.",
        },
        {
            "id": "xl_ooze_to_rule",
            "kind": "contrast",
            "from_scene": "e05s09",
            "to_scene": "e05s10",
            "from_units": [_sc_unit("e05s09", "mechanism")],
            "to_units": [_sc_unit("e05s10", "mechanism")],
            "u_refs": ["ep_ooze_plain", "ep_rule_microhabitat", "E_ooze_rule"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "The apparently uniform abyssal ooze frames Du Preez's general rule that small local differences concentrate life.",
        },
        {
            "id": "xl_rule_to_mud_volcano",
            "kind": "instantiation",
            "from_scene": "e05s10",
            "to_scene": "e05s11",
            "from_units": [_sc_unit("e05s10", "mechanism")],
            "to_units": [_sc_unit("e05s11", "mechanism")],
            "u_refs": ["ep_rule_microhabitat", "ep_mud_volcano_rock"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "First instantiation of Du Preez's seabed rule: microbial carbonate rock creates a foothold in mud.",
        },
        {
            "id": "xl_mud_to_ridge",
            "kind": "escalation",
            "from_scene": "e05s11",
            "to_scene": "e05s13",
            "from_units": [_sc_unit("e05s11", "mechanism")],
            "to_units": [_sc_unit("e05s13", "mechanism")],
            "u_refs": ["ep_mud_volcano_rock", "ep_ridge_mountains", "E_rule_mud"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "Scales the local rocky foothold motif up to submarine mountain chains and the Mid-Atlantic Ridge.",
        },
        {
            "id": "xl_rule_to_skate",
            "kind": "instantiation",
            "from_scene": "e05s10",
            "to_scene": "e05s14",
            "from_units": [_sc_unit("e05s10", "mechanism")],
            "to_units": ["e05s14_e33", "e05s14_e36"],
            "u_refs": ["ep_rule_microhabitat", "T_warm", "T_site"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "Connects the episode's prospective general rule on heat/rock anomalies into the fully grounded volcanic skate nursery.",
        },
        {
            "id": "xl_rule_to_coral",
            "kind": "instantiation",
            "from_scene": "e05s10",
            "to_scene": "e05s15",
            "from_units": [_sc_unit("e05s10", "mechanism")],
            "to_units": [_sc_unit("e05s15", "mechanism")],
            "u_refs": ["ep_rule_microhabitat", "ep_deep_coral_nutrients", "E_rule_coral"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "Instantiates the current/food-supply leg of the seabed rule on a deep coral reef without sunlight.",
        },
        {
            "id": "xl_coral_light_to_spawn",
            "kind": "contrast",
            "from_scene": "e05s15",
            "to_scene": "e05s16",
            "from_units": [_sc_unit("e05s15", "mechanism")],
            "to_units": [_sc_unit("e05s16", "puzzle")],
            "u_refs": ["ep_deep_coral_nutrients", "ep_coral_spawn_mystery", "E_coral_light_spawn"],
            "signal_basis": "lexical_repetition",
            "uncertainty": "certain",
            "note": "Contrasts solved dark-water nutrition with the still-open puzzle of synchronised spawning without moonlight.",
        },
        {
            "id": "xl_rule_to_vents",
            "kind": "escalation",
            "from_scene": "e05s10",
            "to_scene": "e05s19",
            "from_units": [_sc_unit("e05s10", "mechanism")],
            "to_units": [_sc_unit("e05s19", "mechanism")],
            "u_refs": ["ep_rule_microhabitat", "ep_vent_ecosystem", "E_rule_vents"],
            "signal_basis": "thematic_callback",
            "uncertainty": "certain",
            "note": "Culmination of the seabed rule: hydrothermal vents combine food, warmth and firm rock simultaneously.",
        },
        {
            "id": "xl_habitats_to_mining",
            "kind": "callback",
            "from_scene": "e05s14",
            "to_scene": "e05s18",
            "from_units": ["e05s14_e29"],
            "to_units": [_sc_unit("e05s18", "mechanism")],
            "u_refs": ["s_many", "ep_mining_pressure"],
            "signal_basis": "thematic_callback",
            "uncertainty": "tentative",
            "note": "Deep-sea mining stakes draw back to the long-lived nursery and coral habitats introduced in prior scenes.",
        },
    ]
    pipeline.ingest_stage(
        private_ws, "cross_links", cross_links, annotator="adjudicated",
        actor_kind="adjudicated", actor_id="episode_cross_links", timestamp=DETERMINISTIC_TS,
    )

    # Alternative disclosure schedule: move e05s10 (prospective seabed rule) after e05s15 (retrospective synthesis!)
    all_units = u_stage["units"]
    s10_ids = [u["id"] for u in all_units if u["scene_id"] == "e05s10"]
    without_s10 = [u["id"] for u in all_units if u["scene_id"] != "e05s10"]
    last_s15 = max(i for i, uid in enumerate(without_s10) if uid.startswith("e05s15_"))
    rule_deferred = without_s10[: last_s15 + 1] + s10_ids + without_s10[last_s15 + 1 :]

    # Stage 4: Assemble private full-text project AND emit redacted public artifact + private sidecar!
    pub_proj = pipeline.assemble_project(
        private_ws,
        redact_output=public_dir / "project.json",
        sidecar_output=private_sidecar,
        discourse_annotator="adjudicated",
        map_annotator="adjudicated",
        custom_schedules={"rule_deferred": rule_deferred},
        timestamp=DETERMINISTIC_TS,
    )

    # Record dual-annotator series agreement in public project provenance via incremental update
    pub_proj = artifact.apply_update(
        pub_proj,
        [
            {
                "op": "set_extension",
                "target": "project",
                "namespace": "series_agreement",
                "data": {
                    "annotator_a": "series/blue-planet-iii/s01e05.a.json",
                    "annotator_b": "series/blue-planet-iii/s01e05.b.json",
                    "comparison": seq_agreement,
                    "skate_discourse_agreement": skate_d_agree["metrics"],
                    "skate_map_agreement": skate_m_agree["metrics"],
                },
            }
        ],
        actor_kind="tool",
        actor_id="projects/build_examples.py",
        notes="Attach dual-annotator series and skate agreement receipts.",
        timestamp=DETERMINISTIC_TS,
        allow_private_text=False,
    )
    assert artifact.validate_project(pub_proj, allow_private_text=False) == []
    artifact.save_project(public_dir / "project.json", pub_proj)

    # Verify lossless hydration round-trip with private sidecar (SHA-256 checked on every unit!)
    hydrated = artifact.hydrate_project(pub_proj, read(private_sidecar))
    assert artifact.validate_project(hydrated, allow_private_text=True) == []
    hydrated_count = sum(1 for u in hydrated["renderings"][0]["units"] if u.get("text"))
    assert hydrated_count == len(pub_proj["renderings"][0]["units"]) - len(skate_case["units"])

    # Run deterministic analyses on the PUBLIC text-free artifact (proving zero corpus dependency post-annotation!)
    t_an = time.perf_counter()
    an_closure = semantics.evaluate_rendering(pub_proj, "broadcast", semantics_id="closure.v1", options={"include_timeline": False})
    an_sw = semantics.evaluate_rendering(
        pub_proj, "broadcast", semantics_id="scoped-witness.v1", options={"assume": "all", "include_trace": False}
    )
    sched_diff = semantics.compare_renderings(
        pub_proj, "broadcast", "broadcast", semantics_id="closure.v1", schedule_a="order", schedule_b="rule_deferred"
    )
    t_an_ms = (time.perf_counter() - t_an) * 1000.0

    _write_json(public_dir / "analysis_closure.json", an_closure)
    _write_json(public_dir / "analysis_scoped_witness.json", an_sw)
    _write_json(public_dir / "schedule_comparison.json", sched_diff)

    # Fail-closed leak check over the public directory against the private corpus!
    leaks = redact.leaks(public_dir, corpus_dir, n=6)
    assert leaks == [], f"PROTECTED TEXT LEAK DETECTED in {public_dir}: {len(leaks)} hit(s)"

    ws_status = pipeline.workspace_status(private_ws)
    benchmark = {
        "project_id": "bp3-s01e05",
        "project_digest": artifact.canonical_hash(pub_proj),
        "public_project_bytes": (public_dir / "project.json").stat().st_size,
        "scenes": len(pub_proj["renderings"][0]["scenes"]),
        "total_units": len(pub_proj["renderings"][0]["units"]),
        "cross_links": len(pub_proj["renderings"][0]["cross_links"]),
        "machine_candidate_dms_detected_in_private_corpus": md["total_dms"],
        "machine_inferential_dms_detected_in_private_corpus": md["total_inferential_dms"],
        "private_units_hydrated_and_sha256_verified": hydrated_count,
        "public_text_fields_present": sum(1 for u in pub_proj["renderings"][0]["units"] if "text" in u),
        "leakcheck_6gram_hits": len(leaks),
        "pipeline_stages_persisted_in_private_corpus": len(ws_status["stages"]),
    }
    _write_json(public_dir / "benchmark.json", benchmark)
    return {
        **benchmark,
        "runtime": {
            "pipeline_elapsed_ms": ws_status["total_elapsed_ms"],
            "deterministic_analysis_ms": round(t_an_ms, 2),
            "total_build_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "peak_rss_kb": _rss_kb(),
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--corpus", default=os.environ.get("DENS_CORPUS", str(ROOT.parent / "dens-corpus")))
    ap.add_argument("--skip-bp3", action="store_true", help="skip Blue Planet III episode build when corpus is absent")
    args = ap.parse_args()

    out = {"mibz2_post9": build_mibz2_post9(), "mibz2_time": build_mibz2_time()}
    corpus_dir = Path(args.corpus)
    if not args.skip_bp3 and (corpus_dir / "blue-planet-iii/s01e05.en.srt").exists():
        out["bp3_s01e05"] = build_bp3_s01e05(corpus_dir)
    else:
        out["bp3_s01e05"] = {"skipped": f"corpus not found at {corpus_dir}"}
    print(artifact.canonical_dumps(out), end="")


if __name__ == "__main__":
    main()
