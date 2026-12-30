"""The committed Wend graphs and maps still show the mismatch that docs/ARTIFACT-HANDOFF.md asks an artifact to refuse.

This checks the fixture and not an artifact: no code on this branch binds a map to a graph.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/wend-map-graph-binding.json").read_text(encoding="utf8"))


def _load(name):
    return json.loads((ROOT / FIXTURE["case"] / f"{name}.json").read_text(encoding="utf8"))


def _edges(graph):
    return {e["id"]: {k: v for k, v in e.items() if k != "id"} for e in graph["relations"] + graph.get("secondary", [])}


def _references(name):
    return {m["id"]: m for m in _load(name)["map"] if "edge" in m}


def test_digests_name_the_committed_graphs():
    for name, digest in FIXTURE["graphs"].items():
        text = json.dumps(_load(name), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        assert hashlib.sha256(text.encode()).hexdigest() == digest, name


def test_accepted_pairs_resolve():
    for pair in FIXTURE["accept"]:
        refs = _references(pair["map"])
        assert refs and {m["edge"] for m in refs.values()} <= _edges(_load(pair["graph"])).keys()


def test_rejected_pair_passes_an_id_check_and_is_still_wrong():
    own = {p["map"]: p["graph"] for p in FIXTURE["accept"]}
    for pair in FIXTURE["reject"]:
        refs = _references(pair["map"])
        right, wrong = _edges(_load(own[pair["map"]])), _edges(_load(pair["graph"]))
        assert len(refs) == pair["edge_references"]
        assert sum(m["edge"] in wrong for m in refs.values()) == pair["resolving"]
        assert sum(right[m["edge"]] == wrong.get(m["edge"]) for m in refs.values()) == pair["same_edge"]
        w = pair["witness"]
        assert (refs[w["entry"]]["edge"], refs[w["entry"]]["u"]) == (w["edge"], w["u"])
        assert right[w["edge"]] == w["written_against"]
        assert wrong[w["edge"]] == w["would_resolve_to"]
