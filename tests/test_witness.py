"""Differential Python/Lean tests for witness-dependent inference, observation-relative
equivalence, capability enrichment at fixed accepted facts, and both domain probes.
"""

import json
import os
import random
import subprocess
from pathlib import Path
from shutil import which

import pytest

from dens import effects, suggest, witness as W
from dens.model import Case, CaseError

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def wbinary():
    if path := os.environ.get("DENS_WREPLAY"):
        return path
    if not which("lake"):
        pytest.skip("Lean integration needs lake or DENS_WREPLAY")
    subprocess.run(["lake", "build", "wreplay"], cwd=ROOT / "formal", check=True)
    return ROOT / "formal/.lake/build/bin/wreplay"


def _banana_wtheory():
    base = effects.theory(Case(ROOT / "cases/mibz2-post9/v062"), assume="all")
    extra_facts = [
        {"id": "c_row_table", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "c_need_next", "status": "verified", "evidence": ["ev_wit"], "scope": []},
    ]
    extra_rules = [
        {
            "cert": {"id": "W_fd_banana", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "mechanism",
            "premises": ["c_entry", "c_row_table"],
            "witnessPremises": [],
            "conclusion": "c_entry",
        },
        {
            "cert": {"id": "R_layout_from_wit", "status": "verified", "evidence": ["ev_wit", "ev_open"], "scope": []},
            "kind": "entails",
            "premises": [],
            "witnessPremises": [W.make_wreq("explainsAvoid", claim="c_hop", avoid="c_pack")],
            "conclusion": "c_layout",
        },
        {
            "cert": {"id": "R_need_next_from_wit", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "entails",
            "premises": ["c_share"],
            "witnessPremises": [W.make_wreq("hasRule", id="W_fd_banana")],
            "conclusion": "c_need_next",
        },
    ]
    return W.lift_theory(base, extra_facts=extra_facts, extra_rules=extra_rules)


def _wend_pubyear_wtheory():
    base = effects.theory(Case(ROOT / "cases/wend-catch"), assume="all")
    extra_facts = [
        {"id": "p_same_pub_year", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        {"id": "c_pub_year_collides", "status": "verified", "evidence": ["ev_wit"], "scope": []},
    ]
    extra_rules = [
        {
            "cert": {"id": "W_key_inj", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "mechanism",
            "premises": ["p_two", "p_pub"],
            "witnessPremises": [W.make_wreq("hasRule", id="R_never")],
            "conclusion": "c_never",
        },
        {
            "cert": {"id": "R_pub_year_transfer", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            "kind": "entails",
            "premises": ["p_mix", "p_same_pub_year"],
            "witnessPremises": [W.make_wreq("hasRule", id="W_key_inj")],
            "conclusion": "c_pub_year_collides",
        },
    ]
    return W.lift_theory(base, extra_facts=extra_facts, extra_rules=extra_rules)


def test_witness_fixed_fact_enrichment_banana_checked_in_lean(wbinary):
    """Witnesses for already-accepted facts (`c_hop` and `c_entry`) unlock new facts
    (`c_layout` and `c_need_next`) via witness-dependent rules, checked by Lean `wreplay`.
    """
    wt = _banana_wtheory()
    frames = [
        {"unit": "u0", "pos": 0, "ids": ["c_hop", "c_pack", "c_word", "c_entry", "c_share", "c_row_table", "R_layout_from_wit", "R_need_next_from_wit"]},
        {"unit": "u1", "pos": 1, "ids": ["R_hop"]},
        {"unit": "u2", "pos": 2, "ids": ["W_fd_banana"]},
    ]
    report = W.check_witness(W.project_witness(wt, frames, budget=4), wbinary)
    u0, u1, u2 = report["trace"]
    # At u0, all base facts are already accepted, yet both transfer conclusions are blocked!
    assert "c_layout" not in u0["state"]["facts"]
    assert "c_need_next" not in u0["state"]["facts"]
    assert "R_layout_from_wit" in u0["blocked"]
    assert "R_need_next_from_wit" in u0["blocked"]
    # At u1, offering R_hop (whose conclusion c_hop was ALREADY in u0 facts) unlocks c_layout at height 2!
    assert "c_layout" in u1["state"]["facts"]
    assert u1["depths"]["c_layout"] == 2
    assert u1["witnesses"]["R_hop"] == 1
    assert u1["witnesses"]["R_layout_from_wit"] == 2
    # At u2, offering W_fd_banana (whose conclusion c_entry was ALREADY in u0 facts) unlocks c_need_next at height 2!
    assert "c_need_next" in u2["state"]["facts"]
    assert u2["depths"]["c_need_next"] == 2
    assert u2["witnesses"]["W_fd_banana"] == 1
    assert u2["witnesses"]["R_need_next_from_wit"] == 2


def test_witness_fixed_fact_enrichment_wend_pubyear_checked_in_lean(wbinary):
    """Recording `W_key_inj` for already-accepted `c_never` unlocks `c_pub_year_collides`
    at height 3 (R_never -> W_key_inj -> R_pub_year_transfer), verified by Lean `wreplay`.
    """
    wt = _wend_pubyear_wtheory()
    frames = [
        {"unit": "u0", "pos": 0, "ids": ["c_never", "p_pub", "p_two", "p_mix", "p_same_pub_year", "R_never", "R_pub_year_transfer"]},
        {"unit": "u1", "pos": 1, "ids": ["W_key_inj"]},
    ]
    report = W.check_witness(W.project_witness(wt, frames, budget=4), wbinary)
    u0, u1 = report["trace"]
    assert "c_never" in u0["state"]["facts"]
    assert "R_never" in u0["state"]["used"]
    assert "c_pub_year_collides" not in u0["state"]["facts"]
    assert "R_pub_year_transfer" in u0["blocked"]
    assert "c_pub_year_collides" in u1["state"]["facts"]
    assert u1["witnesses"]["R_never"] == 1
    assert u1["witnesses"]["W_key_inj"] == 2
    assert u1["witnesses"]["R_pub_year_transfer"] == 3
    assert u1["depths"]["c_pub_year_collides"] == 3


def test_witness_budget_blocks_chained_witness_derivation(wbinary):
    """A budget of 2 allows `R_never` (h=1) and `W_key_inj` (h=2), but blocks
    `R_pub_year_transfer` (h=3) due to budget exhaustion, confirmed by Lean `wreplay`.
    """
    wt = _wend_pubyear_wtheory()
    frames = [
        {"unit": "u0", "pos": 0, "ids": ["p_pub", "p_two", "p_mix", "p_same_pub_year", "R_never", "W_key_inj", "R_pub_year_transfer"]},
    ]
    r2 = W.check_witness(W.project_witness(wt, frames, budget=2), wbinary)
    r3 = W.check_witness(W.project_witness(wt, frames, budget=3), wbinary)
    assert r2["trace"][0]["blocked"]["R_pub_year_transfer"] == "budget"
    assert "c_pub_year_collides" not in r2["trace"][0]["state"]["facts"]
    assert "c_pub_year_collides" in r3["trace"][0]["state"]["facts"]


def test_observer_relative_equivalence_and_separation(wbinary):
    """`R_why` and `R_why2` are identical under `observer='why'` (both explain `c_pack`),
    distinct under `observer='premise_basis'`, and separated by `explainsFrom`.
    """
    base = effects.theory(Case(ROOT / "cases/mibz2-post9/v062"), assume="all")
    wt = W.lift_theory(
        base,
        extra_facts=[{"id": "c_cache_budget", "status": "verified", "evidence": ["ev_probe"], "scope": []}],
        extra_rules=[
            {
                "cert": {"id": "R_budget", "status": "verified", "evidence": ["ev_probe"], "scope": []},
                "kind": "entails",
                "premises": [],
                "witnessPremises": [W.make_wreq("explainsFrom", claim="c_pack", premise="c_fit")],
                "conclusion": "c_cache_budget",
            }
        ],
    )
    facts = ["c_pack", "c_fit", "c_load"]
    assert W.observe_state(wt, facts, ["R_why"], observer="why") == W.observe_state(wt, facts, ["R_why2"], observer="why")
    assert W.observe_state(wt, facts, ["R_why"], observer="premise_basis") != W.observe_state(wt, facts, ["R_why2"], observer="premise_basis")

    r_fit = W.check_witness(W.project_witness(wt, [{"unit": "0", "pos": 0, "ids": [*facts, "R_why", "R_budget"]}]), wbinary)
    r_load = W.check_witness(W.project_witness(wt, [{"unit": "0", "pos": 0, "ids": [*facts, "R_why2", "R_budget"]}]), wbinary)
    assert "c_cache_budget" in r_fit["trace"][0]["state"]["facts"]
    assert "c_cache_budget" not in r_load["trace"][0]["state"]["facts"]


def test_capability_diff_detects_fixed_fact_enrichment():
    wt = _banana_wtheory()
    diff_hop = W.capability_diff(wt, ["c_hop", "c_pack", "c_word", "c_entry"], [], "R_hop")
    assert diff_hop["fixed_fact_target"] is True
    assert diff_hop["unlocked_facts"] == ["c_layout"]
    diff_fd = W.capability_diff(wt, ["c_entry", "c_share", "c_row_table"], [], "W_fd_banana")
    assert diff_fd["fixed_fact_target"] is True
    assert diff_fd["unlocked_facts"] == ["c_need_next"]


def test_suggest_strictly_blind_to_questions():
    """Deleting `case.Q` completely cannot change `suggest_opportunities` output."""
    c_with_q = Case(ROOT / "cases/wend-catch")
    c_no_q = Case(ROOT / "cases/wend-catch")
    c_no_q.Q = None
    assert c_with_q.Q is not None and c_no_q.Q is None
    s1 = suggest.suggest_opportunities(c_with_q.U, c_with_q.audience)
    s2 = suggest.suggest_opportunities(c_no_q.U, c_no_q.audience)
    assert s1 == s2
    assert s1["question_blind"] is True


def test_suggest_discovers_banana_fd_and_layout_invariance_without_questions():
    witness_data = json.loads((ROOT / "cases/mibz2-post9/witness.json").read_text())
    rows = suggest.banana_witness_rows(witness_data)
    c = Case(ROOT / "cases/mibz2-post9/v053")
    rep = effects.evaluate(c, assume="all")
    end = rep["trace"][-1]
    res = suggest.suggest_opportunities(
        c.U,
        c.audience,
        current_facts=end["state"]["facts"],
        current_offers=end["state"]["offers"],
        current_used=end["state"]["used"],
        blocked=end["blocked"],
        assume="all",
        extra_facts=[
            {"id": "c_row_table", "status": "verified", "evidence": ["ev_wit"], "scope": []},
            {"id": "c_need_next", "status": "verified", "evidence": ["ev_wit"], "scope": []},
        ],
        extra_rules=[
            {
                "cert": {"id": "R_layout_from_wit", "status": "verified", "evidence": ["ev_wit", "ev_open"], "scope": []},
                "kind": "entails",
                "premises": [],
                "witnessPremises": [W.make_wreq("explainsAvoid", claim="c_hop", avoid="c_pack")],
                "conclusion": "c_layout",
            }
        ],
        fd_table=rows,
        fd_targets=["word", "dest", "steps", "bytes_per_entry"],
    )
    kinds = [o["kind"] for o in res["opportunities"]]
    assert "repair_contradicted" in kinds
    assert "invariance_opportunity" in kinds
    assert "fd_counterexample" in kinds
    assert "exclude_rival" in kinds
    repair = next(o for o in res["opportunities"] if o["kind"] == "repair_contradicted")
    assert repair["replaces"] == "X_enable"
    assert repair["rule"] == "R_hop"
    assert "c_pack" in repair["avoids_premises"]
    assert "c_layout" in repair["unlocked_facts"]
    fd_word_dest = next(
        o for o in res["opportunities"]
        if o["kind"] == "fd_counterexample" and o["lhs"] == ["word"] and o["rhs"] == "dest"
    )
    assert fd_word_dest["examples"][0]["shared"]["word"] in {"a banana,", " "}
    inv_layout = next(
        o for o in res["opportunities"]
        if o["kind"] == "invariance_opportunity"
        and o["invariance"]["anchor"] == "row"
        and o["invariance"]["varied"] == "layout"
    )
    assert {"word", "dest", "steps"} <= set(inv_layout["invariance"]["invariant"])
    assert "bytes_per_entry" in inv_layout["invariance"]["sensitive"]


def test_suggest_discovers_wend_pubyear_boundary_without_questions():
    c = Case(ROOT / "cases/wend-catch")
    key_schema = {
        "param_domains": {
            "file_year": [2024, 2025],
            "file_month": [1, 2],
            "year": [2024],
            "month": [1, 2],
        },
        "distinguish_params": ["file_year", "file_month"],
        "shared_prefix_params": ["year", "month"],
    }
    res = suggest.suggest_opportunities(c.U, c.audience, key_schema=key_schema)
    ka = res["key_analysis"]
    assert ka["minimal_separating_keys"] == [["file_year", "file_month"]]
    failing_keys = [b["key"] for b in ka["failing_boundaries"]]
    assert [] in failing_keys
    assert ["month"] in failing_keys
    assert ["file_year"] in failing_keys
    assert ["file_month"] in failing_keys
    pub_year_cx = next(b for b in ka["failing_boundaries"] if b["key"] == ["file_year"])
    assert pub_year_cx["collision"]["run_a"]["file_year"] == pub_year_cx["collision"]["run_b"]["file_year"]
    assert pub_year_cx["collision"]["run_a"]["file_month"] != pub_year_cx["collision"]["run_b"]["file_month"]
    # Writer brief must never leak question ids or texts.
    brief = suggest.format_writer_brief(res)
    assert "q_pickup" not in brief and "q_same" not in brief and "part-01.csv" not in brief


def test_suggest_cli(capsys):
    from dens.cli import main

    main(["suggest", str(ROOT / "cases/wend-catch"), "--brief"])
    out = capsys.readouterr().out
    assert "question-blind" in out
    assert "q_pickup" not in out


def _random_theory(seed):
    """Rules that often require a witness made by an earlier rule, in shuffled order."""
    r = random.Random(seed)
    facts, names = [f"f{i}" for i in range(5)], [f"R{i}" for i in range(8)]
    cert = lambda x: {"id": x, "status": "verified", "evidence": ["ev"], "scope": []}
    rules = []
    for x in names:
        needs = []
        if rules and r.random() < 0.7:
            w = r.choice(rules)
            needs = [r.choice([
                W.make_wreq("hasRule", id=w["cert"]["id"]),
                W.make_wreq("explains", claim=w["conclusion"]),
                W.make_wreq("explainsFrom", claim=w["conclusion"], premise=(w["premises"] or facts)[0]),
                W.make_wreq("explainsAvoid", claim=w["conclusion"], avoid=r.choice(facts)),
            ])]
        rules.append({
            "cert": cert(x),
            "kind": r.choice(["entails", "entails", "mechanism", "contrasts"]),
            "premises": r.sample(facts, r.randint(0 if needs else 1, 1)),
            "witnessPremises": needs,
            "conclusion": r.choice(facts),
        })
    r.shuffle(rules)
    ids = facts[:3] + names
    r.shuffle(ids)
    frames = [{"unit": str(k), "pos": k, "ids": ids[4 * k:4 * k + 4]} for k in range(3)]
    theory = {"facts": [cert(f) for f in facts], "rules": rules, "sources": ["ev"], "assumptions": []}
    return theory, frames, r.randint(1, 6)


def test_random_witness_chains_agree_with_lean(wbinary):
    """The two searches agree away from the hand-built probes, including on chains of witnesses."""
    deep = 0
    for seed in range(150):
        theory, frames, budget = _random_theory(seed)
        report = W.check_witness(W.project_witness(theory, frames, budget=budget), wbinary)
        deep += any(g["witness_dependent"] and g["depth"] >= 3 for row in report["trace"] for g in row["gains"])
    assert deep > 10  # otherwise the agreement would say little about witness premises


def test_witness_comparison_receipt(wbinary):
    data = subprocess.check_output(
        [os.sys.executable, "experiments/witness-premises/compare.py"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": "src", "DENS_WREPLAY": str(wbinary)},
        text=True,
    )
    assert data == (ROOT / "experiments/witness-premises/RESULTS.md").read_text()
