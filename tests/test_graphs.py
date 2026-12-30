"""D and U: what the validators refuse, and what follows from what."""
import xml.etree.ElementTree as ET

import pytest

from dens import erst, ground, inventory as I
from dens.disclose import timeline, validate, verdict

from conftest import rel


def test_toy_is_valid(toy):
    assert erst.check(toy.D, 4) == [] and ground.validate(toy.U) == [] and validate(toy) == []


@pytest.mark.parametrize("change, message", [
    (lambda D: D["relations"].pop(), "whole text"),
    (lambda D: D["relations"][0].update(rel="because"), "not an eRST relation"),
    (lambda D: D["relations"][0].update(satellite=[1, 1]), "not adjacent"),
    (lambda D: D["relations"][0].update(rel="joint-list"), "multinuclear"),
    (lambda D: D["relations"].append({"id": "r9", "rel": "causal-cause", "nucleus": [2, 2], "satellite": [3, 3]}), "already"),
])
def test_primary_tree_is_checked(toy, change, message):
    change(toy.D)
    assert any(message in b for b in erst.check(toy.D, 4))


@pytest.mark.parametrize("edge, signal, message", [
    ({"source": [4, 4], "target": [1, 1]}, None, "constraint 1"),
    ({"source": [4, 4], "target": [1, 1]}, ("semantic", "lexical_chain"), "constraint 1"),
    ({"source": [4, 4], "target": [4, 4]}, ("orphan", "orphan"), "constraint 3"),
    ({"source": [3, 4], "target": [1, 1]}, ("orphan", "orphan"), "constraint 4"),
    ({"source": [4, 4], "target": [1, 1]}, ("orphan", "orphan"), None),
])
def test_secondary_edges_follow_erst(toy, edge, signal, message):
    toy.D["secondary"] = [{"id": "s1", "rel": "causal-result", **edge}]
    if signal:
        toy.D["signals"].append({"id": "g2", "on": "s1", "type": signal[0], "subtype": signal[1], "edu": "e4", "text": "It"})
    bad = erst.check(toy.D, 4)
    assert (bad == []) if message is None else any(message in b for b in bad)


def test_two_secondary_edges_on_one_path_are_refused(toy):
    toy.D["secondary"] = [{"id": f"s{i}", "rel": "causal-result", "source": [4, 4], "target": [1, 1]} for i in (1, 2)]
    toy.D["signals"] += [{"id": f"o{i}", "on": f"s{i}", "type": "orphan", "subtype": "orphan", "edu": "e4", "text": "It"} for i in (1, 2)]
    assert any("constraint 2" in b for b in erst.check(toy.D, 4))


def test_rs4_is_well_formed_and_keeps_every_relation(toy):
    erst.locate_signals(toy.D, toy.edus)
    x = ET.fromstring(erst.to_rs4(toy.D, toy.edus))
    assert [s.text for s in x.iter("segment")] == [u["text"] for u in toy.edus]
    names = [n.get("relname") for n in [*x.iter("segment"), *x.iter("group")]]
    assert names.count("causal-cause") == 1 and names.count("joint-sequence") == 3
    assert [s.get("tokens") for s in x.iter("signal")] == ["8"]


def test_no_u_type_is_an_erst_label():
    assert not set(I.U_TYPES) & I.RELATIONS
    assert all(v <= set(I.U_TYPES) for v in I.PRESENTS.values()) and set(I.PRESENTS) <= I.RELATIONS


def test_inference_needs_every_premise_and_runs_forward_only(toy):
    assert "salty" not in ground.closure(toy.U, {"freeze"}, {"R1"})
    assert "salty" in ground.closure(toy.U, {"freeze", "no_salt"}, {"R1"})
    assert "freeze" not in ground.closure(toy.U, {"salty"}, {"R1"})


def test_a_derivation_is_as_good_as_its_weakest_link(toy):
    toy.U["relations"][0].update(status="hypothesis")
    given, rels = {"freeze", "no_salt", "dense_sinks"}, {"R1", "R2"}
    assert "sinks" not in ground.closure(toy.U, given, rels)
    assert I.STATUS[ground.closure(toy.U, given, rels, "hypothesis")["sinks"][0]] == "hypothesis"


def test_status_needs_evidence(toy):
    toy.U["claims"][0]["evidence"] = []
    assert any("without evidence" in b for b in ground.validate(toy.U))


def test_circular_support_derives_nothing(toy):
    toy.U["relations"] += [rel("C1", "entails", "salty", "warm2"), rel("C2", "entails", "warm2", "salty")]
    toy.U["claims"].append({"id": "warm2", "gloss": "x", "status": "verified", "evidence": ["ev"]})
    assert not {"salty", "warm2"} & set(ground.closure(toy.U, {"dense_sinks"}, {"C1", "C2"}))


@pytest.mark.parametrize("change, expected", [
    ({}, "warranted"), ({"status": "modelled"}, "conditional"), ({"status": "unsupported"}, "unsupported"),
    ({"status": "contradicted"}, "contradicted"), ({"type": "cooccurs"}, "mistyped"), ({"type": "evidences"}, "mistyped"),
])
def test_verdict_is_computed_from_u(toy, change, expected):
    toy.U["relations"][0].update(change)
    assert verdict(toy, toy.M["map"][2]) == expected


def test_a_recorded_verdict_is_refused(toy):
    toy.M["map"][2]["verdict"] = "warranted"
    assert any("computed" in b for b in validate(toy))


def test_timeline(toy):
    T = timeline(toy)
    assert [s.answers["why_salty"] for s in T] == ["open", "open", "open", "licensed", "licensed"]
    assert T[-1].answers["why_sink"] == "licensed" and timeline(toy, acts=I.STRICT)[-1].answers["why_sink"] == "open"
    assert T[0].live == ["wind"] and T[-1].live == []


def test_a_false_link_misleads_and_does_not_license(toy):
    toy.M["map"].append({"id": "m6", "at": ["e2"], "act": "states", "u": ["X"]})
    s = timeline(toy)[-1]
    assert s.answers["is_warm"] == "conflicted" and "warm" in s.apparent and "warm" not in s.warranted
