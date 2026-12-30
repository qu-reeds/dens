"""Only the selected public cases. No episode text, parser or reader experiment."""

import os
import subprocess
from pathlib import Path
from shutil import which

import pytest

from dens import effects
from dens.model import Case, CaseError

ROOT = Path(__file__).resolve().parents[1]
POST = "mibz2-post9/v053"
PUBLISHED = "mibz2-post9/v062"
TAXI = "wend-catch"
SKATE = "bp3-e05-skate"


def case(name):
    return Case(ROOT / "cases" / name)


@pytest.fixture(scope="session")
def binary():
    if path := os.environ.get("DENS_REPLAY"):
        return path
    if not which("lake"):
        pytest.skip("Lean integration needs lake or DENS_REPLAY")
    subprocess.run(["lake", "build"], cwd=ROOT / "formal", check=True)
    return ROOT / "formal/.lake/build/bin/replay"


def at(report, unit):
    return next(t for t in report["trace"] if t["unit"] == unit)


def frames(*steps):
    return [{"unit": str(i), "pos": i, "ids": xs.split()} for i, xs in enumerate(steps)]


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize("name", [POST, PUBLISHED, TAXI, SKATE])
def test_every_prefix(binary, strict, name):
    report = effects.evaluate(case(name), strict=strict, assume="all")
    effects.check(report, binary)
    assert len(report["trace"]) == 1 + len(case(name).units)
    final = report["trace"][-1]
    pilot = {q for q, result in final["pilot"].items() if result == "licensed"}
    expected = {"q_site", "q_used"} if name == SKATE and strict else set()
    assert set(final["answers"]) == pilot - expected


def test_so():
    bad = effects.evaluate(case(POST))
    good = effects.evaluate(case(PUBLISHED))
    a = next(r for r in bad["audit"] if r["edge"] == "r3")
    b = next(r for r in good["audit"] if r["edge"] == "r4")
    assert a["rel"] == b["rel"] == "causal-result"
    assert (a["verdict"], b["verdict"]) == ("contradicted", "warranted")
    end = at(bad, "e5")
    assert {"c_hop", "c_pack"} <= set(end["state"]["facts"])
    assert end["blocked"] == {"X_enable": "contradicted", "X_need": "contradicted"}
    assert end["pilot"]["q_hop"] == "misled"
    assert "q_hop" not in end["answers"]
    assert "R_fit" in at(good, "e6")["witnesses"]
    assert "R_wait" not in at(good, "e6")["witnesses"]


def test_why_after_that():
    charitable = effects.evaluate(case(TAXI))
    assert "c_same" in at(charitable, "x1")["state"]["facts"]
    assert "q_same" not in at(charitable, "e11")["answers"]
    assert at(charitable, "e12")["gains"] == [{"id": "R_same", "known": True, "earlier": True, "depth": 1}]
    strict = effects.evaluate(case(TAXI), strict=True)
    assert "q_same" not in strict["trace"][-1]["answers"]
    assert "q_needs" in at(strict, "e37")["answers"]
    assert "R_tell" in at(strict, "e40")["blocked"]
    assert "R_tell" in at(strict, "e43")["witnesses"]


def test_skate_limits(binary):
    full = effects.evaluate(case(SKATE), assume="all")
    reveal = at(full, "e36")
    assert reveal["pos"] == 2195.4
    assert {g["id"] for g in reveal["gains"]} == {"T_half", "T_many", "T_site"}
    assert {"s_many", "s_used"} <= set(at(full, "e29")["state"]["facts"])
    assert "q_heat" not in reveal["answers"]
    assert "q_heat" in at(full, "e41")["answers"]
    end = full["trace"][-1]
    assert end["blocked"]["T_risk"] == "hypothesis"
    assert end["blocked"]["T_only"] == "unsupported"
    assert set(end["pilot_live"]) == {"v_current", "v_terrain", "v_safe"}
    for opts in ({"assume": ()}, {"assume": "all", "withhold": ["ev_gal"]}):
        changed = effects.check(effects.evaluate(case(SKATE), **opts), binary)
        assert "T_site" not in at(changed, "e36")["witnesses"]


def test_two_reasons_and_one_question(binary):
    # Controlled additions to U's disclosures, not claims about the published text.
    r = effects.project(
        case(PUBLISHED),
        frames("c_pack c_fit c_load", "R_why", "R_why2", "R_why2 c_pack", "c_short"),
        assume="all",
    )
    a, b, c, repeat, padded = effects.check(r, binary)["trace"]
    assert a["state"]["facts"] == b["state"]["facts"] == c["state"]["facts"]
    assert "q_pack" not in a["answers"]
    assert b["answers"] == c["answers"] == ["q_pack"]
    assert set(c["witnesses"]) == {"R_why", "R_why2"}
    assert c["witnesses"] == repeat["witnesses"] == padded["witnesses"]
    assert "c_short" in padded["state"]["facts"]
    assert "q_real" in padded["answers"]  # irrelevant to packing only


def test_budget_and_delayed_application(binary):
    xs = frames("R_pickup", "p_two p_mix R_rule")
    one, two = [effects.check(effects.project(case(TAXI), xs, budget=n), binary) for n in (1, 2)]
    assert at(one, "1")["blocked"]["R_pickup"] == "budget"
    assert "c_pickup" not in at(one, "1")["state"]["facts"]
    assert "R_pickup" not in at(two, "0")["witnesses"]
    assert at(two, "1")["witnesses"] == {"R_rule": 1, "R_pickup": 2}
    assert "q_pickup" in at(two, "1")["answers"]


def test_forgery_and_order(binary):
    u = effects.theory(case(POST))
    r = next(r for r in u["rules"] if r["cert"]["id"] == "R_hop")
    use = {"use": {"r": r}}
    offer = {"offer": {"id": "R_hop"}}
    give = lambda p: {"give": {"p": p}}
    fake = {"use": {"r": dict(r, premises=["c_pack"])}}
    rows = effects.replay(
        u, [[give("c_pack"), use, offer, fake], [give("c_entry"), use], [give("c_word"), use, use]], binary
    )
    assert [row["ok"] for row in rows] == [[True, False, True, False], [True, False], [True] * 3]
    assert rows[-1]["used"] == ["R_hop"]
    assert "c_hop" in rows[-1]["facts"]


def test_bridge_rejects_bad_inputs():
    c = case(POST)
    c.U["evidence"][0].pop("anchor")
    with pytest.raises(CaseError, match="anchor"):
        effects.evaluate(c)
    c = case(SKATE)
    c.units[1]["t"] = 1
    with pytest.raises(CaseError, match="timestamps"):
        effects.evaluate(c)
    with pytest.raises(CaseError, match="unknown"):
        effects.theory(case(TAXI), assume=["typo"])


def test_kernel_examples_use_actual_u():
    data = subprocess.check_output(
        [os.sys.executable, "experiments/effects/slices.py"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": "src"},
        text=True,
    )
    assert data == (ROOT / "formal/Dens/Slices.lean").read_text()


def test_supported_but_scoped(binary):
    no_scope = effects.check(effects.evaluate(case(TAXI)), binary)
    assert "R_all" not in at(no_scope, "e15")["witnesses"]
    enabled = effects.check(effects.evaluate(case(TAXI), assume=["c_all"]), binary)
    assert "q_all" in at(enabled, "e15")["answers"]


def test_construction_and_unrepaired_plan(binary):
    from dens.effect_plan import arrange, verify_account

    c = case(TAXI)
    qs = [q for q in c.Q["questions"] if q["id"] in {"q_same", "q_loss", "q_never", "q_pickup"}]
    with pytest.raises(CaseError, match="R_over.*needs c_over"):
        arrange(c, qs, explain=["c_same"], binary=binary)
    proposal, r = arrange(c, qs, explain=["c_same"], observations=["c_over"], binary=binary)
    order = [row["ids"][0] for row in r["trace"][1:]]
    assert order[0] == "c_same"
    assert order.index("c_free") < order.index("R_same")
    assert order.index("c_over") < order.index("R_over")
    _, direct = arrange(c, qs, policy="direct", observations=["c_over"], binary=binary)
    assert "c_same" not in [x for row in direct["trace"] for x in row["ids"]]
    assert direct["trace"][-1]["answers"] == r["trace"][-1]["answers"]
    text = (ROOT / "experiments/effects/wend.dens.md").read_text()
    audit, report = verify_account(c, text, qs, proposal, binary=binary)
    assert not audit["warnings"]
    assert at(report, "e7")["gains"][0]["known"]
    assert "c_pickup" not in [x for row in report["trace"] for x in row["ids"]]
    assert at(report, "e14")["depths"]["c_pickup"] == 2
    # The pilot accepts this edit, but the causal use now precedes the outcome.
    with pytest.raises(CaseError, match="R_over needs c_over"):
        verify_account(c, text.replace("{c_over}", "{}"), qs, proposal, binary=binary)
    # Changing untagged wording alone cannot affect the calculus.
    _, alt = verify_account(
        c, text.replace("Which two?", "Can you find the pair?"), qs, proposal, binary=binary
    )
    assert report == alt


def test_no_resetting_the_budget_or_hiding_a_shortcut(binary):
    xs = frames("p_two p_mix R_rule", "R_pickup", "p_mix", "c_rule")
    report = effects.check(effects.project(case(TAXI), xs, budget=1), binary)
    assert "q_pickup" not in at(report, "2")["answers"]
    assert "q_pickup" in at(report, "3")["answers"]
    at(report, "3")["depths"]["c_pickup"] = 0
    with pytest.raises(CaseError, match="depths"):
        effects.check(report, binary)


def test_zero_budget_does_not_hide_the_fact(binary):
    report = effects.check(effects.evaluate(case(TAXI), budget=0), binary)
    row = at(report, "e12")
    assert "c_same" in row["state"]["facts"]
    assert "R_same" in row["state"]["offers"]
    assert not row["witnesses"]


def test_positive_gain_and_evidence_are_different():
    report = effects.evaluate(case(SKATE), assume="all")
    before = effects.focus(report, "s_used", "e29")
    after = effects.focus(report, "s_used", "e36")
    assert before["accepted"] == after["accepted"]
    assert before["reasons"] == []
    assert before["other"][0]["kind"] == "evidences"
    assert after["reasons"][0]["kind"] == "history"
    assert after["reasons"][0]["accessible"] == "e36"
    assert "T_site" in after["scope"]
    assert {e["id"] for e in after["evidence"]} >= {"ev_pre", "ev_gal"}
    shared = effects.focus(report, "s_fast", "e36")
    assert {x["rule"]["id"] for x in shared["consequences"]} == {"T_many", "T_site"}


def test_derivation_tree_and_offer_time():
    report = effects.project(case(TAXI), frames("R_pickup", "p_two p_mix R_rule"))
    proof = effects.focus(report, "c_pickup")["accepted"]
    assert proof["height"] == 2
    root = proof["via"][0]
    assert (root["offered"], root["accessible"]) == ("0", "1")
    assert root["premises"][0]["via"][0]["rule"]["id"] == "R_rule"


def test_cli_focus(binary, monkeypatch, capsys):
    import json

    from dens.cli import main

    monkeypatch.setenv("DENS_REPLAY", str(binary))
    main(["effects", str(case(POST).path), "--focus", "c_hop", "--at", "e5"])
    view = json.loads(capsys.readouterr().out)
    assert view["accepted"]["given"] == "e5"
    assert not view["reasons"]
    assert view["blocked"] == {"X_enable": "contradicted"}


def test_receipt(binary):
    data = subprocess.check_output(
        [os.sys.executable, "experiments/effects/receipt.py"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": "src", "DENS_REPLAY": str(binary)},
        text=True,
    )
    assert data == (ROOT / "experiments/effects/RESULTS.md").read_text()


def test_links_only_reveal(binary):
    # Intervention, not narration. No earlier evidential edge or pending offer.
    inputs = frames("s_many", "s_used", "s_vent", "s_fast", "T_half T_many T_site")
    report = effects.check(effects.project(case(SKATE), inputs, assume="all"), binary)
    before, after = report["trace"][-2:]
    assert not before["state"]["offers"] and not before["witnesses"]
    assert before["state"]["facts"] == after["state"]["facts"]
    assert {g["id"] for g in after["gains"] if g["earlier"]} == {"T_half", "T_site", "T_many"}
    assert set(after["answers"]) - set(before["answers"]) == {"q_many", "q_site"}


def test_same_discourse_without_the_interpretation(binary):
    c = case(PUBLISHED)
    c.M["map"] = [m for m in c.M["map"] if m.get("edge") != "r4"]
    result = effects.check(effects.evaluate(c), binary)
    assert next(a for a in result["audit"] if a["edge"] == "r4")["verdict"] == "unmapped"
    assert "c_fit" in result["trace"][-1]["state"]["facts"]
    assert "R_fit" not in result["trace"][-1]["witnesses"]
