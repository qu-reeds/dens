"""Tests for the versioned Explanation Project artifact (`dens.project.v1`), pluggable semantics,
deterministic rendering comparison, incremental updates, executable pipeline, and example projects."""
from __future__ import annotations

import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from dens import artifact, cli, disclose, inventory as I, measures, pipeline, redact, semantics
from dens.model import Case, CaseError, read

ROOT = Path(__file__).resolve().parents[1]
CASE_ROOTS = [
    ROOT / "cases/mibz2-post9",
    ROOT / "cases/mibz2-time",
    ROOT / "cases/wend-catch",
    ROOT / "cases/bp3-e05-skate",
    ROOT / "cases/bp3-e01-clownfish",
    ROOT / "cases/bp3-e03-eelpout",
]


# --- 1. Lossless migration, canonical serialization, and round-trip fidelity ---------------------


@pytest.mark.parametrize("case_root", CASE_ROOTS, ids=lambda p: p.name)
def test_lossless_migration_validation_and_round_trip(case_root, tmp_path):
    proj = artifact.migrate_case(case_root)
    assert proj["schema_version"] == artifact.SCHEMA_VERSION
    assert artifact.validate_project(proj, strict=True) == []

    # Canonical serialization and hash invariance under dict key reordering
    text = artifact.canonical_dumps(proj)
    reloaded = json.loads(text)
    h1 = artifact.canonical_hash(proj)
    h2 = artifact.canonical_hash(reloaded)
    assert h1 == h2
    # Reverse top-level dict insertion order and confirm identical canonical hash
    reordered = {k: reloaded[k] for k in reversed(list(reloaded.keys()))}
    assert artifact.canonical_hash(reordered) == h1

    # Export back to legacy D/U/M/Q layout and verify exact analysis parity
    out_dir = tmp_path / case_root.name
    artifact.export_legacy_case(proj, out_dir)
    for rend in proj["renderings"]:
        c_mem = artifact.to_case(proj, rend["id"])
        exp_dir = out_dir / rend["id"] if len(proj["renderings"]) > 1 else out_dir
        c_exp = Case(exp_dir)
        assert cli.problems(c_exp) == []
        if c_mem.U and c_mem.M:
            assert measures.profile(c_mem) == measures.profile(c_exp)
            # Also verify optimized ClosureSemantics matches legacy measures.leverage & profile
            ev = semantics.evaluate_rendering(proj, rend["id"], semantics_id="closure.v1")
            dq = ev["derived_quantities"]
            assert dq["manifest"] == measures.profile(c_mem)["manifest"]
            assert dq["linkage"] == measures.profile(c_mem)["linkage"]
            assert dq["leverage"] == measures.leverage(c_mem)


def test_rs4_export_single_and_per_scene():
    p_mibz = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    xml_mibz = artifact.export_rs4(p_mibz, "v053")
    root = ET.fromstring(xml_mibz)
    assert len(list(root.iter("segment"))) == 5

    p_bp3 = artifact.load_project(ROOT / "projects/bp3-s01e05/project.json")
    xml_skate = artifact.export_rs4(p_bp3, "broadcast", scene_id="e05s14")
    root2 = ET.fromstring(xml_skate)
    assert len(list(root2.iter("segment"))) == 44


# --- 2. Strict separation, partial/uncertain annotations, and fail-closed redaction --------------


def test_validator_enforces_layer_separation_and_no_stored_verdicts():
    proj = artifact.migrate_case(ROOT / "cases/mibz2-post9")

    # eRST label forbidden inside domain U
    bad1 = copy.deepcopy(proj)
    bad1["domain"]["relations"][0]["type"] = "causal-result"
    assert any("eRST label" in e for e in artifact.validate_project(bad1))

    # Stored verdict refused on U-mapped correspondence entry
    bad2 = copy.deepcopy(proj)
    bad2["renderings"][0]["correspondence"]["primary"]["entries"][0]["verdict"] = "warranted"
    assert any("computed from domain" in e for e in artifact.validate_project(bad2))

    # Out-of-order timecodes refused
    bad3 = artifact.migrate_case(ROOT / "cases/bp3-e05-skate")
    bad3["renderings"][0]["units"][2]["timecode"]["t_start"] = 100.0
    assert any("out-of-order timecode" in e for e in artifact.validate_project(bad3))

    # Unit-ID / ordinal mismatch refused
    bad4 = copy.deepcopy(proj)
    bad4["renderings"][0]["discourse"]["primary"]["relations"][0]["nucleus_units"] = ["e5"]
    assert any("does not match nucleus ordinal span" in e for e in artifact.validate_project(bad4))


def test_partial_and_uncertain_annotations_validate_without_inventing_data():
    proj = artifact.new_project("partial-demo", "Partial uncertain draft")
    proj["domain"]["completeness"] = "draft"
    proj["domain"]["claims"].append({
        "id": "c1", "gloss": "observed cue", "kind": "observation", "status": "hypothesis",
        "uncertainty": "tentative", "conditions": None, "evidence": [], "witnesses": [],
        "note": "not yet checked against primary source", "provenance_refs": [], "extensions": {},
    })
    proj["renderings"].append({
        "id": "r1", "title": "Draft 1", "medium": "draft", "situation": "",
        "source_ref": None, "source_locator": {}, "default_audience_ref": None,
        "parent_rendering_id": None, "rights": {"status": "public", "text_policy": "inline"},
        "scenes": [],
        "units": [
            {"id": "e1", "stable_id": "r1:e1", "ordinal": 1, "kind": "edu", "scene_id": None,
             "source_ref": None, "span": {"char_start": None, "char_end": None, "cue_start": None, "cue_end": None},
             "timecode": {"t_start": None, "t_end": None}, "word_count": 3, "sha256": None,
             "text": "One partial clause.", "supersedes": [], "extensions": {}},
        ],
        "discourse": {"status": "unannotated", "primary": None, "drafts": {}, "extensions": {}},
        "correspondence": {
            "status": "partial",
            "primary": {
                "annotator": "a", "provenance_ref": None, "reviewer_differs": {},
                "entries": [
                    {"id": "m1", "act": "states", "unit_ids": ["e1"], "edge_id": None, "u_refs": [],
                     "hedged": None, "presents": None, "verdict": "indeterminate",
                     "uncertainty": "indeterminate", "alternatives": [], "note": "deferred", "extensions": {}},
                ],
            },
            "drafts": {},
            "extensions": {},
        },
        "disclosure": {"order": ["e1"], "policy": "charitable", "custom_schedules": {}, "extensions": {}},
        "cross_links": [],
        "extensions": {},
    })
    assert artifact.validate_project(proj) == []


def test_redaction_fail_closed_and_hydration_sha256_round_trip():
    proj = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    pub, sidecar = artifact.redact_project(proj, scrub_n=4, timestamp="2026-12-30T00:00:00Z")
    assert artifact.validate_project(pub, allow_private_text=False) == []
    for rend in pub["renderings"]:
        assert all("text" not in u for u in rend["units"])
        for s in (rend["discourse"]["primary"] or {}).get("signals", []):
            assert "text" not in s

    # Injecting protected text back into a public artifact must fail closed
    tampered_pub = copy.deepcopy(pub)
    tampered_pub["renderings"][0]["units"][0]["text"] = "leaked text"
    assert any("protected unit contains inline text" in e for e in artifact.validate_project(tampered_pub, allow_private_text=False))

    # Hydrating with unmodified sidecar restores exact texts and passes validation
    hydrated = artifact.hydrate_project(pub, sidecar)
    assert artifact.validate_project(hydrated, allow_private_text=True) == []
    assert hydrated["renderings"][0]["units"][0]["text"] == proj["renderings"][0]["units"][0]["text"]

    # Tampering with sidecar text fails SHA-256 verification
    bad_sidecar = copy.deepcopy(sidecar)
    rid0 = pub["renderings"][0]["id"]
    uid0 = pub["renderings"][0]["units"][0]["id"]
    bad_sidecar["renderings"][rid0]["units"][uid0]["text"] += " tampered"
    with pytest.raises(CaseError, match="sha256 mismatch"):
        artifact.hydrate_project(pub, bad_sidecar)


# --- 3. Incremental updates without re-running untouched stages ----------------------------------


def test_incremental_updates_track_unit_lineage_and_provenance():
    proj = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    v053_before = copy.deepcopy(artifact.get_rendering(proj, "v053"))
    v062_e1_before = artifact.get_rendering(proj, "v062")["units"][0]["stable_id"]
    prov_before = len(proj["provenance"])

    updated = artifact.apply_update(
        proj,
        [
            {"op": "edit_unit_text", "rendering_id": "v062", "unit_id": "e1",
             "text": "Borrowing from symbolic dynamics (updated),"},
            {"op": "set_disclosure_schedule", "rendering_id": "v062", "name": "reversed",
             "order": ["e6", "e5", "e4", "e3", "e2", "e1"]},
        ],
        actor_kind="human",
        actor_id="editor",
        notes="Minor wording tweak on v062 e1 and added reversed schedule",
        timestamp="2026-12-30T13:00:00Z",
    )
    # Untouched rendering v053 is completely unchanged
    assert artifact.get_rendering(updated, "v053") == v053_before
    # Edited unit keeps stable `id`, updates `stable_id`, and records `supersedes`
    v062_e1_after = artifact.get_rendering(updated, "v062")["units"][0]
    assert v062_e1_after["id"] == "e1"
    assert v062_e1_after["stable_id"] != v062_e1_before
    assert v062_e1_before in v062_e1_after["supersedes"]
    assert "reversed" in artifact.get_rendering(updated, "v062")["disclosure"]["custom_schedules"]
    assert len(updated["provenance"]) == prov_before + 1
    assert updated["provenance"][-1]["inputs"][0]["sha256"] == artifact.canonical_hash(proj)

    # Invalid update fails cleanly and leaves input untouched
    with pytest.raises(CaseError, match="failed validation"):
        artifact.apply_update(proj, [{"op": "upsert_claim", "claim": {"id": "bad", "gloss": "", "status": "verified"}}])


# --- 4. Extensibility for independent effect-semantics investigations ----------------------------


def test_extensible_effect_semantics_plugins_without_core_schema_change():
    """Demonstrate that both witness-premises and focus-retrieval lines can attach namespaced
    extension data and register custom EffectSemantics evaluators without modifying core schema."""
    proj = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    # Attach namespaced extension data for both research lines via core update API
    ext_proj = artifact.apply_update(
        proj,
        [
            {
                "op": "set_extension", "target": "relation", "id": "R_wait",
                "namespace": "witness_premises",
                "data": {"witnessPremises": [{"explains": {"claim": "c_fit"}}]},
            },
            {
                "op": "set_extension", "target": "rendering", "rendering_id": "v062",
                "namespace": "focus_retrieval",
                "data": {"model": "lru-erst-soft", "focus_capacity": 3, "retrieval_budget": 2},
            },
        ],
        timestamp="2026-12-30T13:05:00Z",
    )
    assert artifact.validate_project(ext_proj, strict=True) == []
    # Extensions survive canonical round-trip untouched
    roundtripped = json.loads(artifact.canonical_dumps(ext_proj))
    assert artifact.canonical_hash(roundtripped) == artifact.canonical_hash(ext_proj)

    class MockWitnessPremiseSemantics:
        id = "mock-witness-premises.v0"
        version = "0.1"
        description = "Test plugin reading extensions.witness_premises without schema changes."
        capabilities = ("witness_premises",)

        def evaluate(self, project, rendering_id=None, *, audience_id=None, schedule=None, options=None):
            rend = artifact.get_rendering(project, rendering_id)
            aud = artifact.get_audience(project, audience_id, rend)
            wreqs = {
                r["id"]: r["extensions"]["witness_premises"]["witnessPremises"]
                for r in project["domain"]["relations"]
                if "witness_premises" in r.get("extensions", {})
            }
            base = semantics.evaluate_rendering(project, rend["id"], semantics_id="scoped-witness.v1", options={"assume": "all"})
            wits = base["derived_quantities"]["accessible_witnesses"]
            gated = {rid: ("R_fit" in wits) for rid in wreqs}
            return {
                "schema_version": artifact.ANALYSIS_VERSION,
                "derived": True,
                "project_id": project["project"]["id"],
                "project_digest": artifact.canonical_hash(project),
                "rendering_id": rend["id"],
                "audience_id": aud["id"],
                "schedule": schedule or "order",
                "semantics": {"id": self.id, "version": self.version, "options": options or {}},
                "annotated_evidence": semantics.annotated_evidence_summary(project, rend),
                "derived_quantities": {
                    "answers": base["derived_quantities"]["answers"],
                    "accessible_witnesses": wits,
                    "witness_premise_gates": gated,
                    "focus_config": rend.get("extensions", {}).get("focus_retrieval"),
                },
                "epistemic_limits": semantics.EPISTEMIC_LIMITS,
            }

    plugin = MockWitnessPremiseSemantics()
    semantics.register(plugin)
    try:
        assert any(s["id"] == plugin.id for s in semantics.list_semantics())
        r_v053 = semantics.evaluate_rendering(roundtripped, "v053", semantics_id=plugin.id)
        r_v062 = semantics.evaluate_rendering(roundtripped, "v062", semantics_id=plugin.id)
        assert r_v053["derived_quantities"]["witness_premise_gates"] == {"R_wait": False}
        assert r_v062["derived_quantities"]["witness_premise_gates"] == {"R_wait": True}
        assert r_v062["derived_quantities"]["focus_config"]["focus_capacity"] == 3
        diff = semantics.compare_renderings(roundtripped, "v053", "v062", semantics_id=plugin.id)
        assert "R_fit" in diff["derived_quantities"]["witness_diff"]["gained_witnesses"]
    finally:
        semantics.unregister(plugin.id)


# --- 5. Scoped-witness semantics (PR #3 parity check) --------------------------------------------


def test_scoped_witness_reproduces_wend_how_true_enrichment():
    wend = artifact.migrate_case(ROOT / "cases/wend-catch")
    res = semantics.evaluate_rendering(wend, "original", semantics_id="scoped-witness.v1", options={"assume": "all"})
    assert res["derived"] is True
    how_true = res["derived_quantities"]["how_true_enrichments"]
    # Collision c_same is accepted earlier (x1) and gains its explanatory witness R_same at e12
    assert any(
        ev["unit"] == "e12" and any(e["rule"] == "R_same" and e["conclusion"] == "c_same" for e in ev["enrichments"])
        for ev in how_true
    )
    # Withholding evidence blocks dependent rules cleanly
    res_wh = semantics.evaluate_rendering(
        wend, "original", semantics_id="scoped-witness.v1", options={"assume": "all", "withhold": ["ev_wit"]}
    )
    assert res_wh["derived_quantities"]["accessible_witnesses"] == {}
    assert "c_same" in res_wh["derived_quantities"]["blocked_summary"]


# --- 6. Executable annotation pipeline (prose + timed protected SRT) -----------------------------


def test_pipeline_prose_and_timed_srt_end_to_end(tmp_path):
    # A. Raw prose pipeline with invalid submission rejection + agreement + deterministic analysis
    src = tmp_path / "sample.txt"
    edus = tmp_path / "sample.edus.txt"
    src.write_text("The counter reached 8, so the lamp lit.\n", encoding="utf-8")
    edus.write_text("The counter reached 8,\nso the lamp lit.\n", encoding="utf-8")
    ws = tmp_path / "ws_prose"

    pipeline.init_workspace(
        ws, project_id="lamp-pipe", title="Lamp pipeline test",
        source_path=src, edus_file=edus, rendering_id="v1", timestamp="2026-12-30T00:00:00Z",
    )
    md = pipeline.run_machine_draft(ws, timestamp="2026-12-30T00:00:00Z")
    assert md["total_dms"] == 1 and md["groups"][0]["candidate_dms"][0]["text"] == "so"
    pkt = pipeline.build_packet(ws, "discourse", timestamp="2026-12-30T00:00:00Z")
    assert "Non-binding candidate connectives" in pkt.read_text(encoding="utf-8")

    # Invalid D submission is refused before persisting
    with pytest.raises(CaseError, match="failed eRST validation"):
        pipeline.ingest_stage(ws, "discourse", {"relations": [{"id": "r1", "rel": "not-a-label", "nucleus": [1, 1], "satellite": [2, 2]}], "secondary": [], "signals": []})

    lamp_d = read(ROOT / "examples/lamp/D.json")
    pipeline.ingest_stage(ws, "discourse", lamp_d, annotator="a", timestamp="2026-12-30T00:00:00Z")
    pipeline.ingest_stage(ws, "discourse", lamp_d, annotator="b", timestamp="2026-12-30T00:00:00Z")
    ag = pipeline.score_agreement(ws, "discourse", "a", "b", timestamp="2026-12-30T00:00:00Z")
    assert ag["metrics"]["fine"]["F"] == 1.0
    pipeline.ingest_stage(ws, "discourse", lamp_d, annotator="adjudicated", timestamp="2026-12-30T00:00:00Z")
    pipeline.ingest_stage(
        ws, "domain",
        {"completeness": "adjudicated", "U": read(ROOT / "examples/lamp/U.json"),
         "Q": read(ROOT / "examples/lamp/Q.json"), "audience": read(ROOT / "examples/lamp/audience.json")},
        timestamp="2026-12-30T00:00:00Z",
    )
    pipeline.build_packet(ws, "map", timestamp="2026-12-30T00:00:00Z")
    pipeline.ingest_stage(ws, "map", read(ROOT / "examples/lamp/M.json"), annotator="adjudicated", timestamp="2026-12-30T00:00:00Z")
    assembled = pipeline.assemble_project(ws, output_path=tmp_path / "lamp.project.json", timestamp="2026-12-30T00:00:00Z")
    assert artifact.validate_project(assembled, strict=True) == []
    receipt = pipeline.analyze_workspace(ws, timestamp="2026-12-30T00:00:00Z")
    assert receipt["derived"] is True
    assert receipt["derived_quantities"]["answers_charitable"]["why"] == "licensed"
    st = pipeline.workspace_status(ws)
    assert st["history_count"] >= 9 and st["peak_rss_kb"] > 0

    # B. Timed protected SRT pipeline -> redacted public artifact with zero text + hydration check
    srt_file = tmp_path / "ep.srt"
    srt_file.write_text(
        "1\n00:00:01,000 --> 00:00:03,000\nThe seabed is dark and cold.\n\n"
        "2\n00:00:04,000 --> 00:00:07,000\nBecause volcanic heat rises here, eggs hatch sooner.\n",
        encoding="utf-8",
    )
    ws_srt = tmp_path / "ws_srt"
    pipeline.init_workspace(
        ws_srt, project_id="srt-priv", title="Protected SRT test",
        source_path=srt_file, protected=True, timestamp="2026-12-30T00:00:00Z",
    )
    pipeline.run_machine_draft(ws_srt, timestamp="2026-12-30T00:00:00Z")
    pub_path = tmp_path / "pub.project.json"
    sidecar_path = tmp_path / "private-text.json"
    pub = pipeline.assemble_project(ws_srt, redact_output=pub_path, sidecar_output=sidecar_path, timestamp="2026-12-30T00:00:00Z")
    assert artifact.validate_project(pub, allow_private_text=False) == []
    assert "volcanic" not in pub_path.read_text(encoding="utf-8")
    hyd = artifact.hydrate_project(artifact.load_project(pub_path), read(sidecar_path))
    assert any("volcanic" in u["text"] for u in hyd["renderings"][0]["units"])


# --- 7. Committed two-scale example projects & reproducible deterministic receipts ---------------


def test_committed_example_projects_are_valid_and_reproducible():
    # Scale 1: mibz2-post9 (9 renderings)
    p_post9 = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    assert artifact.validate_project(p_post9, strict=True) == []
    assert len(p_post9["renderings"]) == 9
    assert len(p_post9["domain"]["witnesses"]) == 1
    assert len(p_post9["objectives"]["authorial"]) == 4

    committed_seq = read(ROOT / "projects/mibz2-post9/sequence_comparison.json")
    live_seq = semantics.compare_sequence(p_post9, committed_seq["renderings"], semantics_id="closure.v1")
    assert live_seq == committed_seq

    committed_diff = read(ROOT / "projects/mibz2-post9/diff_v053_to_v062.json")
    live_diff = semantics.compare_renderings(p_post9, "v053", "v062", semantics_id="closure.v1")
    assert live_diff == committed_diff
    assert committed_diff["derived_quantities"]["linkage_diff"]["counterfeit"] == -1
    assert "obj_no_false_packing_link" in committed_diff["derived_quantities"]["objective_diff"]["newly_satisfied"]

    # Scale 1b: mibz2-time (3 renderings)
    p_time = artifact.load_project(ROOT / "projects/mibz2-time/project.json")
    assert artifact.validate_project(p_time, strict=True) == []
    assert len(p_time["renderings"]) == 3

    # Scale 2: Complete Blue Planet III S01E05 episode (22 scenes, 11 cross-scene links, protected text withheld)
    p_bp3 = artifact.load_project(ROOT / "projects/bp3-s01e05/project.json")
    assert artifact.validate_project(p_bp3, allow_private_text=False) == []
    assert p_bp3["project"]["rights"]["status"] == "protected"
    assert p_bp3["project"]["rights"]["text_policy"] == "withheld"
    rend = p_bp3["renderings"][0]
    assert len(rend["scenes"]) == 22
    assert len(rend["cross_links"]) == 11
    assert all("text" not in u for u in rend["units"])

    # Deterministic analysis reproduces committed receipts identically WITHOUT dens-corpus!
    committed_closure = read(ROOT / "projects/bp3-s01e05/analysis_closure.json")
    live_closure = semantics.evaluate_rendering(p_bp3, "broadcast", semantics_id="closure.v1", options={"include_timeline": False})
    assert live_closure == committed_closure
    assert committed_closure["derived"] is True
    assert committed_closure["derived_quantities"]["cross_scene"]["count"] == 11
    assert committed_closure["derived_quantities"]["manifest"]["licensed"] == 7

    committed_sched = read(ROOT / "projects/bp3-s01e05/schedule_comparison.json")
    live_sched = semantics.compare_renderings(
        p_bp3, "broadcast", "broadcast", semantics_id="closure.v1", schedule_a="order", schedule_b="rule_deferred"
    )
    assert live_sched == committed_sched
    assert committed_sched["derived_quantities"]["cross_scene_diff"]["inverted_delta"] == 3
    assert committed_sched["derived_quantities"]["cross_scene_diff"]["median_lag_s_b"] is None


# --- 8. Review regression tests (B1-B6, N1-N4) ---------------------------------------------------


def test_b1_deterministic_pipeline_digest_and_portable_paths(tmp_path):
    """Identical pipeline runs with a fixed timestamp produce identical canonical_hash and no machine-local paths."""
    def _run(ws_name: str) -> dict:
        src = tmp_path / "src.txt"
        src.write_text("Warm water rises. So eggs develop faster.", encoding="utf-8")
        ws = tmp_path / ws_name
        pipeline.init_workspace(
            ws, project_id="det-test", title="Det", source_path=src, timestamp="2026-12-30T00:00:00Z"
        )
        pipeline.run_machine_draft(ws, timestamp="2026-12-30T00:00:00Z")
        return pipeline.assemble_project(ws, timestamp="2026-12-30T00:00:00Z")

    p1 = _run("ws1")
    p2 = _run("ws2")
    assert artifact.canonical_hash(p1) == artifact.canonical_hash(p2)
    for pv in p1["provenance"]:
        assert "elapsed_ms" not in pv.get("metrics", {})
        assert "peak_rss_kb" not in pv.get("metrics", {})

    # Committed public project artifacts must contain zero machine-local paths
    for rel in ("projects/mibz2-post9/project.json", "projects/mibz2-time/project.json", "projects/bp3-s01e05/project.json"):
        raw = (ROOT / rel).read_text(encoding="utf-8")
        assert "/home/" not in raw
        assert "elapsed_ms" not in raw
        assert "peak_rss_kb" not in raw


def test_b2_deep_redaction_and_protected_source_validation():
    """Redaction scrubs protected quotes across metadata/extensions; validator enforces protected sources & withheld policy."""
    proj = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    sample_quote = " ".join(proj["renderings"][0]["units"][0]["text"].split()[:6])
    proj["project"]["description"] = f"Contains leaked quote: {sample_quote}."
    proj["objectives"]["questions"][0]["text"] = f"Question quoting {sample_quote} verbatim?"
    proj["provenance"][0]["notes"] = f"Note with {sample_quote} inside."
    proj["renderings"][0]["situation"] = f"Situation quoting {sample_quote}."
    proj["extensions"]["custom"] = {"excerpt": f"Nested extension quoting {sample_quote}."}

    pub, _sidecar = artifact.redact_project(proj, scrub_n=4, timestamp="2026-12-30T00:00:00Z")
    assert artifact.validate_project(pub, allow_private_text=False) == []
    blob = artifact.canonical_dumps(pub)
    assert sample_quote not in blob

    # Protected source alone (even if project.rights.status == "public") must fail closed if inline text remains
    p_src = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    p_src["sources"][0]["rights"] = "protected"
    errs_src = artifact.validate_project(p_src, allow_private_text=False)
    assert any("text_policy='withheld'" in e for e in errs_src)
    assert any("protected unit contains inline text" in e for e in errs_src)

    # text_policy='withheld' on a public project must also forbid inline text
    p_wh = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    p_wh["project"]["rights"]["text_policy"] = "withheld"
    errs_wh = artifact.validate_project(p_wh, allow_private_text=False)
    assert any("withheld unit contains inline text" in e for e in errs_wh)


def test_b3_custom_and_abridged_schedules_stay_valid_and_non_negative():
    """Reordered and abridged custom schedules keep projective D, non-negative retro lags, and consistent cross-link lag_s."""
    p_bp3 = artifact.load_project(ROOT / "projects/bp3-s01e05/project.json")
    ev_def = semantics.evaluate_rendering(p_bp3, "broadcast", semantics_id="closure.v1", schedule="rule_deferred")
    # All retrospective lags under a custom schedule must be >= 0
    for rv in ev_def["derived_quantities"]["reveals"]:
        for claim, lag in (rv.get("retro") or {}).items():
            assert lag >= 0, f"negative retro lag {lag} for {claim}"
    # Under custom reordered schedule, lag_s must be None (no sign contradiction with inverted lag_units)
    cs = ev_def["derived_quantities"]["cross_scene"]
    assert cs["inverted_count"] == 3
    assert cs["median_lag_s"] is None
    assert all(link["lag_s"] is None for link in cs["links"])

    # Abridged schedule omitting units must not crash closure.v1 or scoped-witness.v1
    p_post9 = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    rend = artifact.get_rendering(p_post9, "v062")
    full_ids = [u["id"] for u in rend["units"]]
    rend["disclosure"]["custom_schedules"]["abridged"] = list(reversed(full_ids[:-2]))
    ev_ab = semantics.evaluate_rendering(p_post9, "v062", semantics_id="closure.v1", schedule="abridged")
    assert ev_ab["derived"] is True
    for rv in ev_ab["derived_quantities"]["reveals"]:
        for lag in (rv.get("retro") or {}).values():
            assert lag >= 0
    sw_ab = semantics.evaluate_rendering(
        p_post9, "v062", semantics_id="scoped-witness.v1", schedule="abridged", options={"assume": "all"}
    )
    assert sw_ab["derived"] is True


def test_b4_per_scene_surface_normalization_and_strict_policy_bridges():
    """per_scene discourse surface rates normalize by annotated EDUs; strict disclosure.policy doesn't corrupt charitable bridges."""
    p_bp3 = artifact.load_project(ROOT / "projects/bp3-s01e05/project.json")
    ev = semantics.evaluate_rendering(p_bp3, "broadcast", semantics_id="closure.v1", options={"include_timeline": False})
    surf = ev["derived_quantities"]["surface"]
    assert surf["edus"] == 429
    assert surf["annotated_discourse_edus"] == 44
    assert surf["discourse_coverage_ratio"] == round(44 / 429, 3)
    assert surf["inferential_per_edu"] == round(4 / 44, 3)

    # Setting disclosure.policy = "strict" must not cause charitable bridges to contradict answers_charitable
    p_post9 = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    rend = artifact.get_rendering(p_post9, "v062")
    rend["disclosure"]["policy"] = "strict"
    ev_p = semantics.evaluate_rendering(p_post9, "v062", semantics_id="closure.v1")
    ans_c = ev_p["derived_quantities"]["answers_charitable"]
    bridges = ev_p["derived_quantities"]["bridges"]
    for qid, status in ans_c.items():
        if status in ("licensed", "conflicted"):
            assert qid not in bridges


def test_b5_pipeline_map_validates_against_adjudicated_discourse(tmp_path):
    """ingest_stage('map', ..., annotator='a') validates edges against D.adjudicated even when D.a has different edge IDs."""
    src = tmp_path / "doc.txt"
    src.write_text("Warm water rises. So eggs hatch faster.", encoding="utf-8")
    ws = tmp_path / "ws"
    pipeline.init_workspace(ws, project_id="b5", title="B5", source_path=src, timestamp="2026-12-30T00:00:00Z")

    # D.a uses edge id r_draft_only; D.adjudicated uses edge id r_adj_only
    d_a = {"relations": [{"id": "r_draft_only", "rel": "causal-result", "nucleus": [1, 1], "satellite": [2, 2]}], "secondary": [], "signals": []}
    d_adj = {"relations": [{"id": "r_adj_only", "rel": "causal-result", "nucleus": [1, 1], "satellite": [2, 2]}], "secondary": [], "signals": []}
    pipeline.ingest_stage(ws, "discourse", d_a, annotator="a", timestamp="2026-12-30T00:00:00Z")
    pipeline.ingest_stage(ws, "discourse", d_adj, annotator="adjudicated", timestamp="2026-12-30T00:00:00Z")

    dom = {
        "U": {
            "evidence": [{"id": "ev1", "kind": "paper", "source": "s"}],
            "claims": [
                {"id": "c1", "gloss": "warm", "status": "verified", "evidence": ["ev1"]},
                {"id": "c2", "gloss": "fast", "status": "verified", "evidence": ["ev1"]},
            ],
            "relations": [{"id": "R1", "type": "causes", "premises": ["c1"], "conclusion": "c2", "status": "verified", "evidence": ["ev1"]}],
            "rivals": [],
        },
        "Q": {"questions": [{"id": "q1", "text": "why?", "kind": "why", "goal": ["R1"], "wrong": []}]},
        "audience": {"id": "aud", "claims": [], "relations": []},
    }
    pipeline.ingest_stage(ws, "domain", dom, timestamp="2026-12-30T00:00:00Z")
    m_a = {"map": [{"id": "m1", "edge": "r_adj_only", "act": "states", "u": ["R1"]}]}
    with pytest.raises(CaseError, match="nothing says which graph"):
        pipeline.ingest_stage(ws, "map", m_a, annotator="a", timestamp="2026-12-30T00:00:00Z")
    with pytest.raises(CaseError, match="no edge r_adj_only"):
        pipeline.ingest_stage(ws, "map", m_a, annotator="a", graph="a", timestamp="2026-12-30T00:00:00Z")
    res = pipeline.ingest_stage(ws, "map", m_a, annotator="a", graph="adjudicated", timestamp="2026-12-30T00:00:00Z")
    assert res["v1_map"]["entries"][0]["edge_id"] == "r_adj_only"


def test_b6_validate_project_returns_errors_not_keyerror_on_malformed_inputs():
    """Malformed inputs must produce structured validation errors rather than unhandled KeyError."""
    p = artifact.new_project("bad-input", "Malformed")
    p["domain"]["completeness"] = "draft"
    p["domain"]["claims"] = [{"id": "c1", "gloss": "g", "status": "bogus_status"}]
    p["objectives"]["questions"] = [{"id": "q1", "text": "t", "goal": ["c1"], "wrong": ["c1"]}]
    p["renderings"] = [{
        "id": "r1",
        "title": "R1",
        "medium": "draft",
        "scenes": [],
        "units": [{"scene_id": "s_missing"}],
        "discourse": {
            "status": "draft",
            "primary": {
                "annotator": "a",
                "scope": "rendering",
                "relations": [{"id": "r1", "rel": "causal-result"}],
                "secondary": [],
                "signals": [],
            },
            "drafts": {},
        },
        "correspondence": {"status": "unannotated", "primary": None, "drafts": {}},
        "disclosure": {"order": [], "policy": "charitable", "custom_schedules": {}},
        "cross_links": [],
    }]
    errs = artifact.validate_project(p)
    assert errs
    assert any("bogus_status" in e for e in errs)
    assert any("unit missing id" in e for e in errs)
    assert any("unknown scene_id" in e for e in errs)


def test_n1_n2_n3_n4_review_fixes(tmp_path):
    """Covers N1 (legacy_extra & per_scene export), N2 (scalar --opt & enum), N3 (objectives/compare), N4 (hydrate/dotted annotator/CaseError)."""
    # N1: M.json['changed']/review and audience.json['where'] preserved across migrate -> export
    proj_p9 = artifact.migrate_case(ROOT / "cases/mibz2-post9")
    exp_dir = tmp_path / "exp_p9"
    artifact.export_legacy_case(proj_p9, exp_dir)
    orig_aud = read(ROOT / "cases/mibz2-post9/audience.json")
    exp_aud = read(exp_dir / "audience.json")
    if "where" in orig_aud:
        assert exp_aud["where"] == orig_aud["where"]
    orig_m = read(ROOT / "cases/mibz2-post9/v062/M.json")
    exp_m = read(exp_dir / "v062/M.json")
    for k in ("changed", "review"):
        if k in orig_m:
            assert exp_m[k] == orig_m[k]

    # N1: per_scene export on bp3-s01e05 scene e05s14 produces a valid legacy case
    p_bp3 = artifact.load_project(ROOT / "projects/bp3-s01e05/project.json")
    skate_exp = tmp_path / "exp_skate"
    artifact.export_legacy_case(p_bp3, skate_exp, rendering_id="broadcast", scene_id="e05s14")
    assert cli.problems(Case(skate_exp)) == []

    # N2: scalar string options in ScopedWitnessSemantics & disallowed machine_draft on domain/correspondence
    sw = semantics.evaluate_rendering(
        p_bp3, "broadcast", semantics_id="scoped-witness.v1",
        options={"assume": "T_site", "withhold": "ev_hoff", "include_trace": False},
    )
    assert sw["derived_quantities"]["assumed"] == ["T_site"]
    assert sw["derived_quantities"]["withheld"] == ["ev_hoff"]
    assert "trace" not in sw["derived_quantities"]
    assert sw["derived_quantities"]["trace_length"] == 430

    p_bad_enum = copy.deepcopy(proj_p9)
    p_bad_enum["domain"]["completeness"] = "machine_draft"
    p_bad_enum["renderings"][0]["correspondence"]["status"] = "machine_draft"
    errs_enum = artifact.validate_project(p_bad_enum)
    assert any("domain.completeness invalid" in e for e in errs_enum)
    assert any("invalid correspondence.status" in e for e in errs_enum)

    # N3: compare_renderings distinguishes regressed vs pre-existing unsatisfied preserve_capability
    p_comm = artifact.load_project(ROOT / "projects/mibz2-post9/project.json")
    d53_62 = semantics.compare_renderings(p_comm, "v053", "v062")
    od = d53_62["derived_quantities"]["objective_diff"]
    assert od["preserved_capability_regressed"] == []
    assert od["preserved_capability_unsatisfied"] == ["obj_preserve_hop_reason"]
    # v051b satisfies obj_preserve_hop_reason while v053 loses it -> regressed!
    d51_53 = semantics.compare_renderings(p_comm, "v051b", "v053")
    assert d51_53["derived_quantities"]["objective_diff"]["preserved_capability_regressed"] == ["obj_preserve_hop_reason"]

    # N3: empty target on answer_question fails; audience_ref honored
    p_obj = copy.deepcopy(p_comm)
    p_obj["audiences"].append({"id": "expert", "description": "knows c_hop", "claims": ["c_hop", "c_word", "c_pack"], "relations": ["R_hop"]})
    p_obj["objectives"]["authorial"].extend([
        {"id": "obj_empty", "kind": "answer_question", "description": "empty", "targets": {}, "mode": "charitable", "priority": "required"},
        {"id": "obj_expert_hop", "kind": "answer_question", "description": "expert", "audience_ref": "expert", "targets": {"questions": ["q_hop"]}, "mode": "charitable", "priority": "required"},
    ])
    ev_obj = semantics.evaluate_rendering(p_obj, "v062", audience_id="thread-reader")
    by_oid = {o["id"]: o for o in ev_obj["derived_quantities"]["objectives"]}
    assert by_oid["obj_empty"]["satisfied"] is False
    assert "objective declares no targets" in by_oid["obj_empty"]["reasons"]
    assert by_oid["obj_expert_hop"]["audience_id"] == "expert"
    assert by_oid["obj_expert_hop"]["satisfied"] is True

    # N4: hydrate_project rejects wrong project_id and records hydrate provenance; set_extension raises CaseError; dotted annotator works
    pub, sidecar = artifact.redact_project(proj_p9, timestamp="2026-12-30T00:00:00Z")
    bad_sidecar = copy.deepcopy(sidecar)
    bad_sidecar["project_id"] = "other-project"
    with pytest.raises(CaseError, match="sidecar project_id"):
        artifact.hydrate_project(pub, bad_sidecar)
    hyd = artifact.hydrate_project(pub, sidecar, timestamp="2026-12-30T00:00:00Z")
    assert hyd["provenance"][-1]["stage"] == "hydrate"

    with pytest.raises(CaseError, match="unknown rendering"):
        artifact.apply_update(proj_p9, [{"op": "set_extension", "target": "rendering", "rendering_id": "missing", "namespace": "x", "data": {}}])

    # Dotted annotator ID in pipeline
    src_dot = tmp_path / "dot.txt"
    src_dot.write_text("First clause. Second clause.", encoding="utf-8")
    ws_dot = tmp_path / "ws_dot"
    pipeline.init_workspace(ws_dot, project_id="dot-ann", title="Dot", source_path=src_dot, timestamp="2026-12-30T00:00:00Z")
    d_dot = {"relations": [{"id": "r1", "rel": "joint-list", "parts": [[1, 1], [2, 2]]}], "secondary": [], "signals": []}
    pipeline.ingest_stage(ws_dot, "discourse", d_dot, annotator="gpt-5.4", timestamp="2026-12-30T00:00:00Z")
    assembled_dot = pipeline.assemble_project(ws_dot, discourse_annotator="gpt-5.4", timestamp="2026-12-30T00:00:00Z")
    assert assembled_dot["renderings"][0]["discourse"]["primary"]["annotator"] == "gpt-5.4"

