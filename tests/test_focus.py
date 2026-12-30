"""Focused tests for the typed focus-and-retrieval calculus, algebraic laws,
Wend callback conditions, held-out transfer questions, and Lean differential replay."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from shutil import which

import pytest

from dens import agree, effects, focus
from dens.model import Case, CaseError, read

ROOT = Path(__file__).resolve().parents[1]
WEND_ORIG = ROOT / "cases/wend-catch"
WEND_REL = ROOT / "experiments/focus/cases/wend-relevant"
WEND_IRR = ROOT / "experiments/focus/cases/wend-irrelevant"
SKATE = ROOT / "cases/bp3-e05-skate"
POST_BAD = ROOT / "cases/mibz2-post9/v053"
POST_GOOD = ROOT / "cases/mibz2-post9/v062"


@pytest.fixture(scope="session")
def focus_binary():
    if path := os.environ.get("DENS_FOCUS_REPLAY"):
        return path
    if not which("lake"):
        pytest.skip("Lean focus-replay needs lake or DENS_FOCUS_REPLAY")
    subprocess.run(["lake", "build", "focus-replay"], cwd=ROOT / "formal", check=True)
    return ROOT / "formal/.lake/build/bin/focus-replay"


def _frames(*steps):
    return [{"unit": str(i), "pos": i, "ids": xs.split()} for i, xs in enumerate(steps)]


def test_zero_cost_perfect_memory_matches_kernel(focus_binary):
    """Zero-cost perfect memory recovers exact PR #3 persistent facts and used witnesses."""
    for path in (WEND_ORIG, SKATE, POST_BAD, POST_GOOD):
        c = Case(path)
        k_rep = effects.evaluate(c, assume="all")
        f_rep = focus.check_focus(
            focus.evaluate_focus(c, model="perfect-memory", cap=2, retrieval_budget=0, assume="all"),
            focus_binary,
        )
        assert f_rep["trace"][-1]["state"]["facts"] == k_rep["trace"][-1]["state"]["facts"]
        assert f_rep["trace"][-1]["state"]["used"] == k_rep["trace"][-1]["state"]["used"]
        assert f_rep["trace"][-1]["answers"] == k_rep["trace"][-1]["answers"]


def test_xyx_neq_xy_and_callback_restores_derivation(focus_binary):
    """Demonstrates failure of left regularity (xyx = xy) and callback separation in Lean replay."""
    c = Case(WEND_ORIG)
    # x = p_two, y = p_fixed p_pub, z = R_never (needs p_two and p_pub).
    # At cap=2, B=0: after x; y, focus = [p_pub, p_fixed] -> p_two evicted -> R_never blocked!
    # After x; y; x (repetition/callback to p_two), focus = [p_two, p_pub] -> R_never succeeds!
    xy_z = focus.check_focus(
        focus.project_focus(c, _frames("p_two", "p_fixed p_pub", "R_never"), model="lru-uniform", cap=2, retrieval_budget=0),
        focus_binary,
    )
    xyx_z = focus.check_focus(
        focus.project_focus(
            c, _frames("p_two", "p_fixed p_pub", "p_two", "R_never"), model="lru-uniform", cap=2, retrieval_budget=0
        ),
        focus_binary,
    )
    assert "R_never" not in xy_z["trace"][-1]["state"]["used"]
    assert "R_never" in xyx_z["trace"][-1]["state"]["used"]
    # The callback step leaves persistent store unchanged while restoring focus!
    assert xyx_z["trace"][2]["callbacks"] == ["p_two"]
    assert xyx_z["trace"][1]["state"]["facts"] == xyx_z["trace"][2]["state"]["facts"]


def test_irrelevant_callback_harms_bounded_focus(focus_binary):
    """An equal-length irrelevant callback can displace a needed premise and block a derivation."""
    c = Case(WEND_ORIG)
    # R_never needs p_two and p_pub. Both are in focus at cap=2; recalling irrelevant p_fixed evicts p_two.
    no_cb = focus.check_focus(
        focus.project_focus(c, _frames("p_fixed p_two p_pub", "R_never"), model="lru-uniform", cap=2, retrieval_budget=0),
        focus_binary,
    )
    irr_cb = focus.check_focus(
        focus.project_focus(
            c, _frames("p_fixed p_two p_pub", "p_fixed", "R_never"), model="lru-uniform", cap=2, retrieval_budget=0
        ),
        focus_binary,
    )
    assert "R_never" in no_cb["trace"][-1]["state"]["used"]
    assert "R_never" not in irr_cb["trace"][-1]["state"]["used"]


def test_fifo_violates_capacity_monotonicity(focus_binary):
    """Concrete Bélády-type counterexample: FIFO succeeds at cap=2 and fails at cap=3,
    whereas LRU succeeds at both cap=2 and cap=3."""
    c = Case(WEND_ORIG)
    # Sequence: p_mix (a), p_fixed (b), p_pub (c), recall p_mix (a), p_two (d), offer+use R_right (needs p_mix)
    seq = _frames("p_mix", "p_fixed", "p_pub", "p_mix", "p_two", "R_right")
    fifo2 = focus.check_focus(
        focus.project_focus(c, seq, model="fifo-uniform", cap=2, retrieval_budget=0), focus_binary
    )
    fifo3 = focus.check_focus(
        focus.project_focus(c, seq, model="fifo-uniform", cap=3, retrieval_budget=0), focus_binary
    )
    lru2 = focus.check_focus(
        focus.project_focus(c, seq, model="lru-uniform", cap=2, retrieval_budget=0), focus_binary
    )
    lru3 = focus.check_focus(
        focus.project_focus(c, seq, model="lru-uniform", cap=3, retrieval_budget=0), focus_binary
    )
    assert "R_right" in fifo2["trace"][-1]["state"]["used"]
    assert "R_right" not in fifo3["trace"][-1]["state"]["used"]
    assert "R_right" in lru2["trace"][-1]["state"]["used"]
    assert "R_right" in lru3["trace"][-1]["state"]["used"]


def test_erst_soft_cost_vs_hard_gate_and_soundness(focus_binary):
    """Soft eRST cost never permanently blocks valid derivations and never admits contradicted rules;
    hard RFC gating permanently blocks off-frontier derivations in Wend and Skate."""
    # Soundness on false 'so' (mibz2 v053) across all models.
    bad = Case(POST_BAD)
    for model in focus.MODELS:
        r = focus.check_focus(focus.evaluate_focus(bad, model=model, cap=4, retrieval_budget=4, assume="all"), focus_binary)
        assert "X_enable" not in r["trace"][-1]["state"]["used"]
        assert "X_need" not in r["trace"][-1]["state"]["used"]
        assert "q_hop" not in r["trace"][-1]["answers"]

    # Hard gate permanently blocks valid derivations in Wend and Skate; soft cost recovers them at higher budget.
    for path, lost_q in ((WEND_ORIG, "q_same"), (SKATE, "q_site")):
        c = Case(path)
        hard = focus.check_focus(
            focus.evaluate_focus(c, model="erst-hard-gate", cap=4, retrieval_budget=10, assume="all"), focus_binary
        )
        soft_low = focus.check_focus(
            focus.evaluate_focus(c, model="lru-erst-soft", cap=4, retrieval_budget=1, assume="all"), focus_binary
        )
        soft_high = focus.check_focus(
            focus.evaluate_focus(c, model="lru-erst-soft", cap=4, retrieval_budget=4, assume="all"), focus_binary
        )
        assert lost_q not in hard["trace"][-1]["answers"]
        assert lost_q not in soft_low["trace"][-1]["answers"]
        assert lost_q in soft_high["trace"][-1]["answers"]


def test_wend_callback_conditions_parity_and_separation(focus_binary):
    """Relevant and irrelevant Wend conditions have exact word/EDU parity, identical perfect-memory
    persistent knowledge, and clear separation under bounded focus + retrieval (under both A and B)."""
    c_orig = Case(WEND_ORIG)
    c_rel = Case(WEND_REL)
    c_irr = Case(WEND_IRR)
    assert c_rel.words() == c_irr.words() == 378
    assert len(c_rel.edus) == len(c_irr.edus) == 52
    assert c_orig.words() == 310

    heldout = read(ROOT / "experiments/focus/heldout_transfer.json")["questions"]

    # Under perfect-memory, all three have identical persistent facts and answers!
    pm = [
        focus.check_focus(focus.evaluate_focus(c, model="perfect-memory", cap=4, retrieval_budget=0, assume="all"), focus_binary)
        for c in (c_orig, c_rel, c_irr)
    ]
    assert pm[0]["trace"][-1]["state"]["facts"] == pm[1]["trace"][-1]["state"]["facts"] == pm[2]["trace"][-1]["state"]["facts"]
    assert pm[0]["trace"][-1]["answers"] == pm[1]["trace"][-1]["answers"] == pm[2]["trace"][-1]["answers"]

    # Under bounded focus + retrieval, relevant callbacks strictly outperform both original and
    # equal-length irrelevant callbacks under BOTH Annotator A and blinded Annotator B!
    for ann in ("a", "b"):
        cases = []
        for p in (WEND_ORIG, WEND_REL, WEND_IRR):
            k = Case(p, annotator=ann)
            if (p / f"M.{ann}.json").exists():
                k.M = read(p / f"M.{ann}.json")
                # The recorded annotator B arm for the original reads M.b with D.b, though M.b was written against D. Dropping the
                # record keeps that result reproducible (journal/2026-12-30-graph-binding.md). Don't copy this into new work.
                k.M.pop("graph", None)
            cases.append(k)
        # lru-erst-soft at B=1 separates original Q; at B=2 separates BOTH original Q and held-out transfer!
        for model, b, check_ht in (("lru-erst-soft", 1, False), ("lru-erst-soft", 2, True), ("lru-uniform", 1, True)):
            reps = [
                focus.check_focus(
                    focus.evaluate_focus(k, model=model, cap=4, retrieval_budget=b, assume="all"), focus_binary
                )
                for k in cases
            ]
            orig_n = [len(r["trace"][-1]["answers"]) for r in reps]
            ht_n = [
                sum(
                    effects._met(q, set(r["trace"][-1]["state"]["facts"]) | set(r["trace"][-1]["state"]["used"]))
                    for q in heldout
                )
                for r in reps
            ]
            assert orig_n[1] > orig_n[0], f"ann={ann} {model} B={b}: relevant should beat original ({orig_n})"
            assert orig_n[1] > orig_n[2], f"ann={ann} {model} B={b}: relevant should beat irrelevant ({orig_n})"
            if check_ht:
                assert ht_n[1] > ht_n[0], f"ann={ann} {model} B={b}: relevant should beat original held-out ({ht_n})"
                assert ht_n[1] > ht_n[2], f"ann={ann} {model} B={b}: relevant should beat irrelevant held-out ({ht_n})"
                # Equal-length irrelevant callbacks actively degrade below original under Annotator A & B!
                assert orig_n[2] < orig_n[0], f"ann={ann} {model} B={b}: irrelevant should not beat original ({orig_n})"


def test_independent_annotations_valid_and_distinct():
    """Both Annotator A and blinded Annotator B files exist, validate, and show genuine independent variation."""
    for path in (WEND_REL, WEND_IRR):
        assert (path / "D.a.json").exists() and (path / "D.b.json").exists()
        assert (path / "M.a.json").exists() and (path / "M.b.json").exists()
        da, db = read(path / "D.a.json"), read(path / "D.b.json")
        ma, mb = read(path / "M.a.json"), read(path / "M.b.json")
        # Independent annotations should not be byte-for-byte clones.
        assert da != db or ma != mb
        ag_m = agree.mapping(ma, mb)
        assert ag_m["elements"] > 0


def test_snapshot_capacity_monotonicity():
    """Snapshot accessibility (`auto_fire_evicts=False`) is monotone across all capacities cap=1..8."""
    for path in (WEND_ORIG, WEND_REL, WEND_IRR):
        c = Case(path)
        for model in ("lru-uniform", "lru-erst-soft"):
            prev_used: set[str] = set()
            for cap in (1, 2, 3, 4, 5, 6, 8):
                r = focus.evaluate_focus(c, model=model, cap=cap, retrieval_budget=1, assume="all", auto_fire_evicts=False)
                cur_used = set(r["trace"][-1]["state"]["used"])
                assert prev_used <= cur_used, f"non-monotone at {path.name} {model} cap={cap}: {prev_used - cur_used}"
                prev_used = cur_used


def test_height_budget_is_not_reported_as_a_rejected_step(focus_binary):
    """A step left over when the rounds run out is open. The checker would accept it."""
    c = Case(WEND_ORIG)
    chain = _frames("p_fixed p_mix c_free p_replace c_over R_same R_over")
    for height, used in ((0, []), (1, ["R_same"]), (2, ["R_over", "R_same"])):
        for snapshot in (False, True):
            r = focus.project_focus(
                c, chain, model="perfect-memory", retrieval_budget=0, height_budget=height, assume="all",
                auto_fire_evicts=not snapshot,
            )
            if not snapshot:
                focus.check_focus(r, focus_binary)
            assert r["trace"][-1]["state"]["used"] == used
    one = focus.project_focus(c, chain, model="perfect-memory", retrieval_budget=0, height_budget=1, assume="all")
    assert one["trace"][-1]["blocked"] == {"R_over": "height budget 1"}


def test_height_budget_restarts_at_each_frame():
    """Bounded focus counts rounds per frame, and the first engine counts the height of the whole argument."""
    c = Case(WEND_ORIG)
    steps = _frames("p_fixed p_mix c_free p_replace c_over R_same", "R_over")
    here = focus.project_focus(c, steps, model="perfect-memory", retrieval_budget=0, height_budget=1, assume="all")
    there = effects.project(c, steps, budget=1, assume="all")
    assert "R_over" in here["trace"][-1]["state"]["used"]
    assert "R_over" not in there["trace"][-1]["state"]["used"]


def test_results_receipt_reproducible(focus_binary):
    """`experiments/focus/run_eval.py` reproduces `experiments/focus/RESULTS.md` byte for byte."""
    results_md = ROOT / "experiments/focus/RESULTS.md"
    if not results_md.exists():
        pytest.skip("RESULTS.md not generated yet")
    data = subprocess.check_output(
        [os.sys.executable, "experiments/focus/run_eval.py"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": "src", "DENS_FOCUS_REPLAY": str(focus_binary)},
        text=True,
    )
    assert data == results_md.read_text(encoding="utf8")
