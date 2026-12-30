"""A map is bound to the exact graph its edge ids were written against (docs/ARTIFACT-HANDOFF.md).

The fixture is a mismatch that happened: every edge id of a Wend map exists in another annotator's graph and names a
different edge there. The first tests keep the fixture true to the committed files. The rest hold the artifact, the
pipeline and the case folders to it.
"""

import copy
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from dens import artifact, binding, cli, pipeline, semantics
from dens.model import Case, CaseError, read

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/wend-map-graph-binding.json").read_text(encoding="utf8"))
WEND = ROOT / FIXTURE["case"]
TS = "2026-12-30T00:00:00Z"


def _load(name):
    return json.loads((WEND / f"{name}.json").read_text(encoding="utf8"))


def _edges(graph):
    return {e["id"]: {k: v for k, v in e.items() if k != "id"} for e in graph["relations"] + graph.get("secondary", [])}


def _references(name):
    return {m["id"]: m for m in _load(name)["map"] if "edge" in m}


def _own():
    return {p["map"]: p["graph"] for p in FIXTURE["accept"]}


# --- The fixture is true to the committed files ----------------------------------------------------


def test_digests_name_the_committed_graphs():
    for name, digest in FIXTURE["graphs"].items():
        text = json.dumps(_load(name), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        assert hashlib.sha256(text.encode()).hexdigest() == digest == binding.file_digest(_load(name)), name


def test_accepted_pairs_resolve():
    for pair in FIXTURE["accept"]:
        refs = _references(pair["map"])
        assert refs and {m["edge"] for m in refs.values()} <= _edges(_load(pair["graph"])).keys()


def test_rejected_pairs_pass_an_id_check_and_are_still_wrong():
    for pair in FIXTURE["reject"]:
        refs = _references(pair["map"])
        right, wrong = _edges(_load(_own()[pair["map"]])), _edges(_load(pair["graph"]))
        assert len(refs) == pair["edge_references"]
        assert sum(m["edge"] in wrong for m in refs.values()) == pair["resolving"]
        assert sum(right[m["edge"]] == wrong.get(m["edge"]) for m in refs.values()) == pair["same_edge"]
        w = pair["witness"]
        assert (refs[w["entry"]]["edge"], refs[w["entry"]]["u"]) == (w["edge"], w["u"])
        assert refs[w["entry"]].get("note", "") == w.get("note", "")
        assert right[w["edge"]] == w["written_against"]
        assert wrong[w["edge"]] == w["would_resolve_to"]


# --- The artifact ----------------------------------------------------------------------------------


@pytest.fixture
def wend():
    proj = artifact.migrate_case(WEND)
    proj["renderings"] = [r for r in proj["renderings"] if r["id"] == "original"]
    assert artifact.validate_project(proj, strict=True) == []
    return proj


def _rend(proj):
    return proj["renderings"][0]


def _swapped(proj):
    """D.b in the primary graph's place, under the unchanged primary map."""
    bad = copy.deepcopy(proj)
    disc = _rend(bad)["discourse"]
    disc["primary"] = {**disc["drafts"]["b"], "annotator": "adjudicated"}
    return bad


def _mismatch(errors):
    assert errors and all("graph binding mismatch" in e for e in errors), errors
    assert not any("no edge" in e for e in errors)
    return errors


def test_every_map_is_bound_to_the_graph_the_fixture_names(wend):
    corr = _rend(wend)["correspondence"]
    for name, cmap in (("M", corr["primary"]), ("M.a", corr["drafts"]["a"]), ("M.b", corr["drafts"]["b"])):
        assert _own()[name] == "D"
        assert cmap["graph_binding"]["graph"] == "primary"
        assert cmap["graph_binding"]["sha256"] == binding.graph_digest(_rend(wend)["discourse"]["primary"])
        assert cmap["graph_binding"]["edges"]["r32"]["rel"] == "explanation-evidence"


def test_the_wend_mismatch_is_refused_by_validation_and_analysis(wend):
    bad = _swapped(wend)
    errors = _mismatch(artifact.validate_project(bad))
    want = _rend(wend)["correspondence"]["primary"]["graph_binding"]["sha256"]
    got = binding.graph_digest(_rend(bad)["discourse"]["primary"])
    assert "M.primary" in errors[0] and want in errors[0] and got in errors[0] and "9 of its 9 edges differ" in errors[0]
    for sem in ("closure.v1", "scoped-witness.v1"):
        with pytest.raises(CaseError, match="graph binding mismatch"):
            semantics.evaluate_rendering(bad, semantics_id=sem)
    with pytest.raises(CaseError, match="graph binding mismatch"):
        artifact.to_case(bad)
    # Asking for annotator b's graph brings b's map, which was written against D too
    with pytest.raises(CaseError, match=r"M\.drafts\.b: graph binding mismatch"):
        semantics.evaluate_rendering(wend, options={"annotator": "b"})


def test_the_mismatch_is_refused_after_export_and_reimport(wend, tmp_path):
    with pytest.raises(CaseError, match="cannot export.*graph binding mismatch"):
        artifact.export_legacy_case(_swapped(wend), tmp_path / "bad")

    out = tmp_path / "wend"
    artifact.export_legacy_case(wend, out)
    assert read(out / "M.b.json")["graph"]["file"] == "D.json"
    again = artifact.migrate_case(out)
    assert artifact.validate_project(again, strict=True) == []
    assert _rend(again)["correspondence"]["primary"]["graph_binding"] == _rend(wend)["correspondence"]["primary"]["graph_binding"]

    reloaded = json.loads(artifact.canonical_dumps(_swapped(again)))
    _mismatch(artifact.validate_project(reloaded))

    # D.b's file in D.json's place is found by its digest, though every id in the map resolves
    shutil.copy(out / "D.b.json", out / "D.json")
    with pytest.raises(CaseError, match="graph binding mismatch"):
        artifact.migrate_case(out)
    assert any("graph binding mismatch" in p for p in cli.problems(Case(out)))


@pytest.mark.parametrize("edit", ["label", "span", "secondary", "signal"])
def test_any_single_change_to_the_graph_unbinds_the_map(wend, edit):
    disc = _rend(wend)["discourse"]["primary"]
    if edit == "label":
        next(r for r in disc["relations"] if r["rel"] == "elaboration-additional")["rel"] = "elaboration-attribute"
    elif edit == "span":
        r = next(r for r in disc["relations"] if "nucleus" in r and r["nucleus"][1] > r["nucleus"][0])
        r["nucleus"] = [r["nucleus"][0], r["nucleus"][1] - 1]
    elif edit == "secondary":
        disc["secondary"] = disc["secondary"][1:] or [{"id": "s_new", "rel": "causal-cause", "source": [3, 3], "target": [1, 1]}]
    else:
        disc["signals"][0]["subtype"] = "changed"
    assert any("graph binding mismatch" in e for e in artifact.validate_project(wend))
    with pytest.raises(CaseError, match="graph binding mismatch"):
        semantics.evaluate_rendering(wend)


def test_every_edge_of_the_graph_is_covered(wend):
    disc = _rend(wend)["discourse"]["primary"]
    before = binding.graph_digest(disc)
    for r in disc["relations"]:
        held, r["rel"] = r["rel"], "changed"
        assert binding.graph_digest(disc) != before, r["id"]
        r["rel"] = held
        key = "parts" if "parts" in r else "satellite"
        held, r[key] = r[key], [[1, 1], [2, 2]] if key == "parts" else [999, 999]
        assert binding.graph_digest(disc) != before, r["id"]
        r[key] = held
    assert binding.graph_digest(disc) == before


def test_an_unbound_map_is_refused_unless_it_is_a_draft_that_says_so(wend):
    corr = _rend(wend)["correspondence"]
    corr["primary"]["graph_binding"] = None
    assert any("M.primary: unbound" in e for e in artifact.validate_project(wend))
    corr["primary"]["graph_binding"] = {"unbound": True}
    assert any("M.primary: unbound" in e for e in artifact.validate_project(wend)), "the correspondence is adjudicated"
    corr["status"] = "draft"
    assert artifact.validate_project(wend) == []
    with pytest.raises(CaseError, match="unbound"):
        semantics.evaluate_rendering(wend)

    corr["drafts"]["b"]["graph_binding"] = None
    assert any("M.drafts.b: unbound" in e for e in artifact.validate_project(wend))
    corr["drafts"]["b"]["graph_binding"] = {"unbound": True}
    assert artifact.validate_project(wend) == []


def test_redaction_and_hydration_keep_the_binding(wend):
    pub, side = artifact.redact_project(wend, timestamp=TS)
    assert artifact.validate_project(pub) == []
    full = artifact.hydrate_project(pub, side, timestamp=TS)
    assert artifact.validate_project(full, allow_private_text=True) == []
    _mismatch(artifact.validate_project(_swapped(pub)))


def test_editing_a_graph_never_moves_its_map_and_rebinding_checks_each_edge(wend):
    disc = _rend(wend)["discourse"]["primary"]
    rid = _rend(wend)["id"]
    used = binding.references(_rend(wend)["correspondence"]["primary"])

    # A change to an edge no map uses still needs a deliberate move, which has nothing to accept
    graph = copy.deepcopy(disc)
    next(r for r in graph["relations"] if r["rel"] == "elaboration-additional" and r["id"] not in used)["rel"] = "elaboration-attribute"
    edit = {"op": "set_discourse", "rendering_id": rid, "graph": graph}
    moves = [{"op": "rebind_correspondence", "rendering_id": rid, "draft": d} for d in (None, "a", "b")]
    with pytest.raises(CaseError, match="graph binding mismatch"):
        artifact.apply_update(wend, [edit], timestamp=TS)
    moved = artifact.apply_update(wend, [edit, *moves], timestamp=TS)
    bound = _rend(moved)["correspondence"]["primary"]["graph_binding"]
    assert bound["rebound"][0]["from"] == _rend(wend)["correspondence"]["primary"]["graph_binding"]["sha256"]
    assert bound["rebound"][0]["changed"] == []
    assert "rebind:original/M.primary" in moved["provenance"][-1]["target"]["layer"]

    # A change to a mapped edge has to be named
    next(r for r in graph["relations"] if r["id"] == "r32")["rel"] = "explanation-justify"
    with pytest.raises(CaseError, match="r32 was explanation-evidence"):
        artifact.apply_update(wend, [edit, *moves], timestamp=TS)
    moved = artifact.apply_update(wend, [edit, *({**m, "accept_changed": ["r32"]} for m in moves)], timestamp=TS)
    assert _rend(moved)["correspondence"]["primary"]["graph_binding"]["rebound"][0]["changed"] == ["r32"]

    # D.b can't be slipped in: all nine edges would have to be accepted
    swap = {"op": "set_discourse", "rendering_id": rid, "graph": _rend(wend)["discourse"]["drafts"]["b"]}
    with pytest.raises(CaseError, match="r3 was .*r37 was "):
        artifact.apply_update(wend, [swap, *moves], timestamp=TS)


def test_new_map_entries_say_which_graph_they_were_written_against(wend):
    rid = _rend(wend)["id"]
    entry = {"id": "m_new", "act": "states", "edge_id": "r1", "unit_ids": [], "u_refs": [], "verdict": "organisational"}
    op = {"op": "set_correspondence", "rendering_id": rid, "mode": "merge", "correspondence": {"entries": [entry]}}
    with pytest.raises(CaseError, match="need `graph`"):
        artifact.apply_update(wend, [op], timestamp=TS)
    out = artifact.apply_update(wend, [{**op, "graph": "primary"}], timestamp=TS)
    assert "r1" in _rend(out)["correspondence"]["primary"]["graph_binding"]["edges"]
    # Appending by hand, without the binding, is caught
    _rend(wend)["correspondence"]["primary"]["entries"].append(entry)
    assert any("without binding them" in e for e in artifact.validate_project(wend))


def test_receipts_name_the_graph_and_its_role(wend):
    row = {"role": "correspondence", "graph": "primary", "sha256": binding.graph_digest(_rend(wend)["discourse"]["primary"])}
    assert semantics.evaluate_rendering(wend)["graphs"] == [{**row, "map": "primary"}]
    assert semantics.evaluate_rendering(wend, options={"map_annotator": "b"})["graphs"] == [{**row, "map": "b"}]
    diff = semantics.compare_renderings(wend, "original", "original")
    assert diff["graphs"]["from"] == diff["graphs"]["to"] == [{**row, "map": "primary"}]


def test_an_engine_says_which_witness_requirements_it_ignores(wend):
    assert "not_honoured" not in semantics.evaluate_rendering(wend)
    wend["domain"]["relations"][0]["extensions"]["witness_premises"] = {"witnessPremises": []}
    got = semantics.evaluate_rendering(wend, semantics_id="scoped-witness.v1")["not_honoured"]
    assert got[0]["extension"] == "witness_premises" and got[0]["on"] == [wend["domain"]["relations"][0]["id"]]


# --- The pipeline ---------------------------------------------------------------------------------


@pytest.fixture
def workspace(tmp_path):
    lamp = ROOT / "examples/lamp"
    (tmp_path / "s.txt").write_text("The counter reached 8, so the lamp lit.\n", encoding="utf8")
    (tmp_path / "e.txt").write_text("The counter reached 8,\nso the lamp lit.\n", encoding="utf8")
    ws = tmp_path / "ws"
    pipeline.init_workspace(ws, project_id="lamp", title="Lamp", source_path=tmp_path / "s.txt", edus_file=tmp_path / "e.txt", timestamp=TS)
    pipeline.ingest_stage(ws, "domain", {"U": read(lamp / "U.json"), "Q": read(lamp / "Q.json"), "audience": read(lamp / "audience.json")}, timestamp=TS)
    return ws, read(lamp / "D.json"), read(lamp / "M.json")


def _relabel(D):
    D = copy.deepcopy(D)
    D["relations"][0]["rel"] = "explanation-evidence"
    D["signals"] = []
    return D


def test_a_pipeline_map_is_bound_to_the_graph_in_its_packet(workspace):
    ws, D, M = workspace
    pipeline.ingest_stage(ws, "discourse", D, annotator="a", timestamp=TS)
    pipeline.ingest_stage(ws, "discourse", _relabel(D), annotator="b", timestamp=TS)
    with pytest.raises(CaseError, match="name one with --graph"):
        pipeline.build_packet(ws, "map", timestamp=TS)
    with pytest.raises(CaseError, match="nothing says which graph"):
        pipeline.ingest_stage(ws, "map", M, annotator="a", timestamp=TS)
    pipeline.ingest_stage(ws, "discourse", D, annotator="adjudicated", timestamp=TS)
    pipeline.build_packet(ws, "map", timestamp=TS)
    got = pipeline.ingest_stage(ws, "map", M, annotator="b", timestamp=TS)
    assert got["v1_map"]["graph_binding"]["graph"] == "adjudicated", "b's map isn't bound to b's graph"
    proj = pipeline.assemble_project(ws, timestamp=TS)
    assert _rend(proj)["correspondence"]["primary"]["graph_binding"]["graph"] == "primary"

    # The graph is adjudicated again: the packet, the submitted map and the assembly all notice
    pipeline.ingest_stage(ws, "discourse", _relabel(D), annotator="adjudicated", timestamp=TS)
    with pytest.raises(CaseError, match="Its packet showed adjudicated"):
        pipeline.ingest_stage(ws, "map", M, annotator="b", timestamp=TS)
    with pytest.raises(CaseError, match="graph binding mismatch"):
        pipeline.assemble_project(ws, timestamp=TS)
    edge = binding.references(M)[0]
    with pytest.raises(CaseError, match=f"{edge} was"):
        pipeline.ingest_stage(ws, "map", M, annotator="b", graph="adjudicated", timestamp=TS)
    got = pipeline.ingest_stage(ws, "map", M, annotator="b", graph="adjudicated", accept_changed=[edge], timestamp=TS)
    assert got["v1_map"]["graph_binding"]["rebound"][0]["changed"] == [edge]
    pipeline.assemble_project(ws, timestamp=TS)


def test_a_map_file_that_records_its_graph_is_held_to_it(workspace):
    ws, D, M = workspace
    pipeline.ingest_stage(ws, "discourse", D, annotator="a", timestamp=TS)
    M = {**M, "graph": binding.file_record(M, D)}
    assert pipeline.ingest_stage(ws, "map", M, timestamp=TS)["v1_map"]["graph_binding"]["graph"] == "a"
    pipeline.ingest_stage(ws, "discourse", _relabel(D), annotator="a", timestamp=TS)
    with pytest.raises(CaseError, match="graph binding mismatch"):
        pipeline.ingest_stage(ws, "map", M, graph="a", timestamp=TS)


# --- Case folders ---------------------------------------------------------------------------------


def _run(*args):
    try:
        cli.main([str(a) for a in args])
    except SystemExit as e:
        return e.code or 0
    return 0


def test_audit_refuses_another_annotators_graph(capsys):
    assert "graph binding mismatch" in _run("audit", WEND, "--annotator", "b")
    assert _run("audit", WEND) == 0


def test_bind_records_the_graph_of_a_case_and_moves_it_on_purpose(tmp_path, capsys):
    case = tmp_path / "wend"
    shutil.copytree(WEND, case)
    assert _run("bind", case) == 0
    assert read(case / "M.json")["graph"]["sha256"] == FIXTURE["graphs"]["D"]
    assert _run("validate", case) == 0

    D = read(case / "D.json")
    next(r for r in D["relations"] if r["id"] == "r32")["rel"] = "explanation-justify"
    (case / "D.json").write_text(json.dumps(D), encoding="utf8")
    assert _run("validate", case) == 1
    with pytest.raises(CaseError, match="graph binding mismatch"):
        artifact.migrate_case(case)
    assert "use --rebind" in _run("bind", case)
    assert _run("bind", case, "--rebind") != 0
    assert _run("bind", case, "--rebind", "--accept", "r32") == 0
    assert read(case / "M.json")["graph"]["rebound"][0]["changed"] == ["r32"]
    assert _run("validate", case) == 1, "M.b is still on the old graph"
    assert _run("bind", case, "--annotator", "b", "--rebind", "--accept", "r32") == 0
    assert _run("validate", case) == 0
    capsys.readouterr()


def test_an_annotators_map_that_could_mean_two_graphs_is_left_unbound(tmp_path):
    """The callback cases of the focus research: M.b was written against D.b there, and against D in cases/wend-catch."""
    case = tmp_path / "wend"
    shutil.copytree(ROOT / "experiments/focus/cases/wend-relevant", case)
    proj = artifact.migrate_case(case)
    drafts = _rend(proj)["correspondence"]["drafts"]
    assert drafts["b"]["graph_binding"]["unbound"] and "r36" in drafts["b"]["graph_binding"]["why"]
    assert drafts["a"]["graph_binding"]["graph"] == "primary", "D.a and D agree on every edge it uses"
    with pytest.raises(CaseError, match="unbound"):
        semantics.evaluate_rendering(proj, options={"annotator": "b"})
    assert _run("bind", case, "--annotator", "b", "--graph", "D.b.json") == 0
    proj = artifact.migrate_case(case)
    assert _rend(proj)["correspondence"]["drafts"]["b"]["graph_binding"]["graph"] == "b"
    assert artifact.validate_project(proj, strict=True) == []
    assert semantics.evaluate_rendering(proj, options={"annotator": "b"})["graphs"][0]["graph"] == "b"


# --- Ways round the check that a review found ------------------------------------------------------


def test_naming_a_graph_for_new_entries_cannot_bind_old_ones(wend):
    _rend(wend)["correspondence"]["drafts"]["b"]["graph_binding"] = {"unbound": True}
    op = {"op": "set_correspondence", "rendering_id": "original", "draft": "b", "graph": "b", "mode": "merge", "correspondence": {"entries": []}}
    with pytest.raises(CaseError, match="is unbound"):
        artifact.apply_update(wend, [op], timestamp=TS)


def test_replacing_a_map_is_no_way_round_rebinding_it(wend):
    corr = _rend(wend)["correspondence"]
    ops = [{"op": "set_discourse", "rendering_id": "original", "graph": _rend(wend)["discourse"]["drafts"]["b"]}]
    for draft, cmap in ((None, corr["primary"]), ("a", corr["drafts"]["a"]), ("b", corr["drafts"]["b"])):
        ops.append({"op": "set_correspondence", "rendering_id": "original", "draft": draft, "graph": "primary",
                    "correspondence": {**cmap, "graph_binding": None}})
    with pytest.raises(CaseError, match="r32 was explanation-evidence"):
        artifact.apply_update(wend, ops, timestamp=TS)
    used = binding.references(corr["primary"])
    out = artifact.apply_update(wend, [ops[0], *({**o, "accept_changed": used} for o in ops[1:])], timestamp=TS)
    assert _rend(out)["correspondence"]["primary"]["graph_binding"]["rebound"][0]["changed"] == used
    assert "rebind:original/M.primary" in out["provenance"][-1]["target"]["layer"]


def test_an_edge_without_unit_ids_cannot_carry_a_binding(wend):
    disc = _rend(wend)["discourse"]["primary"]
    for r in disc["relations"]:
        r.pop("nucleus_units", None)
    with pytest.raises(CaseError, match="no unit ids"):
        binding.bind(_rend(wend)["correspondence"]["primary"], disc, "primary")


@pytest.mark.parametrize("command", ["audit", "timeline", "why", "profile", "stress", "suggest", "validate"])
def test_every_case_analysis_refuses_a_recorded_mismatch(tmp_path, capsys, command):
    case = tmp_path / "wend"
    shutil.copytree(WEND, case)
    assert _run(command, case) == 0
    shutil.copy(case / "D.b.json", case / "D.json")
    code = _run(command, case)
    assert "graph binding mismatch" in f"{code}{capsys.readouterr().out}" and code


def test_validate_checks_annotators_maps_beside_the_final_one(tmp_path, capsys):
    case = tmp_path / "wend"
    shutil.copytree(WEND, case)
    M = read(case / "M.json")
    del M["graph"]
    (case / "M.json").write_text(json.dumps(M), encoding="utf8")
    D = read(case / "D.json")
    next(r for r in D["relations"] if r["id"] == "r32")["rel"] = "explanation-justify"
    (case / "D.json").write_text(json.dumps(D), encoding="utf8")
    assert _run("validate", case) == 1 and "M.b.json: graph binding mismatch" in capsys.readouterr().out


def test_publishing_keeps_a_maps_binding(tmp_path):
    from dens import redact
    case, pub = tmp_path / "wend", tmp_path / "pub"
    shutil.copytree(WEND, case)
    redact.publish(case, pub)
    assert read(pub / "D.json") != read(case / "D.json")
    proj = artifact.migrate_case(pub)
    assert _rend(proj)["correspondence"]["drafts"]["b"]["graph_binding"]["graph"] == "primary"
    shutil.copy(case / "D.b.json", case / "D.json")
    with pytest.raises(CaseError, match="graph binding mismatch"):
        redact.publish(case, tmp_path / "pub2")


def test_a_new_entry_on_an_unchanged_graph_is_bound_without_accepting_anything(tmp_path, capsys):
    case = tmp_path / "wend"
    shutil.copytree(WEND, case)
    M = read(case / "M.json")
    M["map"].append({"id": "m_new", "edge": "r1", "act": "states", "u": [], "verdict": "organisational"})
    (case / "M.json").write_text(json.dumps(M), encoding="utf8")
    assert _run("validate", case) == 1 and "Run dens bind" in capsys.readouterr().out
    assert _run("bind", case) == 0 and _run("validate", case) == 0
    assert "r1" in read(case / "M.json")["graph"]["edges"] and "rebound" not in read(case / "M.json")["graph"]


def test_the_pipeline_believes_a_map_that_says_it_is_unbound(workspace, tmp_path):
    ws, D, M = workspace
    pipeline.ingest_stage(ws, "discourse", D, annotator="a", timestamp=TS)
    pipeline.build_packet(ws, "map", timestamp=TS)
    with pytest.raises(CaseError, match="says it is unbound"):
        pipeline.ingest_stage(ws, "map", {**M, "graph": {"unbound": True}}, timestamp=TS)
    with pytest.raises(CaseError, match="already holds annotations"):
        pipeline.init_workspace(ws, project_id="lamp", title="Lamp", source_path=tmp_path / "s.txt", timestamp=TS)
