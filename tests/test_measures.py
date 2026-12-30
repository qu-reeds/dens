"""Perturbations with a known answer, on the toy and on every annotated case."""
import pytest

from dens import inventory as I, stress
from dens.disclose import timeline
from dens.measures import bridges, leverage, profile
from dens.model import Case

from conftest import CASES, claim

FULL = [c for c in map(Case, CASES) if c.D and c.M and c.U]
ids = [c.id for c in FULL]


@pytest.mark.parametrize("case", FULL, ids=ids)
def test_connectives_alone_add_nothing(case):
    a, b = stress.summary(case), stress.summary(stress.inject(case))
    assert b["inferential_per_edu"] >= a["inferential_per_edu"]
    assert (b["licensed"], b["gain"], b["explained"]) == (a["licensed"], a["gain"], a["explained"])


@pytest.mark.parametrize("case", FULL, ids=ids)
def test_repetition_and_padding_add_nothing(case):
    a = stress.summary(case)
    for b in (stress.summary(stress.repeat(case)), stress.summary(stress.pad(case))):
        assert (b["licensed"], b["gain"], b["explained"]) == (a["licensed"], a["gain"], a["explained"])


@pytest.mark.parametrize("case", FULL, ids=ids)
def test_order_changes_when_and_never_what(case):
    end = timeline(case)[-1].answers
    back = [u["id"] for u in reversed(case.units)]
    assert timeline(case, order=back)[-1].answers == end


@pytest.mark.parametrize("case", FULL, ids=ids)
def test_dropping_what_leverage_names_loses_it(case):
    for x, lost in leverage(case).items():
        answers = timeline(case, drop={x})[-1].answers
        assert all(answers[q] != "licensed" for q in lost if not q.startswith("why:"))


@pytest.mark.parametrize("case", FULL, ids=ids)
def test_a_bridge_licenses_its_question(case):
    for q, sets in bridges(case).items():
        for b in sets[:2]:
            c = Case(case.path)
            c.audience = {"claims": [*c.audience.get("claims", []), *(x for x in b if x in {k["id"] for k in c.U["claims"]})],
                          "relations": [*c.audience.get("relations", []), *(x for x in b if x in {k["id"] for k in c.U["relations"]})]}
            assert timeline(c)[-1].answers[q] in ("licensed", "conflicted")


def test_dropping_a_link_lowers_the_manifest_side_only(toy):
    a, b = stress.summary(toy), stress.summary(stress.drop_relation(toy, "R1"))
    assert b["licensed"] < a["licensed"] and b["inferential_per_edu"] == a["inferential_per_edu"]


def test_injected_links_are_counted_as_counterfeit():
    from conftest import Toy
    t = Toy()
    t.D["relations"][1] = {"id": "r2", "rel": "elaboration-additional", "nucleus": [1, 1], "satellite": [2, 3]}
    t.D["relations"].append({"id": "r3", "rel": "elaboration-additional", "nucleus": [1, 3], "satellite": [4, 4]})
    s = profile(stress.inject(t, 2))
    assert s["linkage"]["counterfeit"] == 2 and s["manifest"]["licensed"] == profile(t)["manifest"]["licensed"]


def test_a_false_link_counts_wherever_the_text_was_cut(toy):
    """Splitting a unit in two moves a link onto an edge of D. The count must not notice."""
    toy.M["map"].append({"id": "m9", "at": ["e1"], "act": "states", "u": ["X"], "hedged": False})
    whole = profile(toy)["linkage"]
    toy.D["relations"][1]["parts"][0] = [1, 2]
    toy.D["relations"] = [{"id": "r2", "rel": "joint-sequence", "parts": [[1, 3], [4, 4]]},
                          {"id": "r3", "rel": "causal-result", "nucleus": [1, 1], "satellite": [2, 3]}, toy.D["relations"][0]]
    toy.M["map"][-1] = {"id": "m9", "edge": "r3", "act": "states", "u": ["X"], "hedged": False}
    cut = profile(toy)["linkage"]
    assert whole["counterfeit"] == cut["counterfeit"] == 1 and whole["presented"] == cut["presented"] == 2
    assert (whole["in_discourse"], cut["in_discourse"]) == (1, 2)


def test_a_false_link_that_is_only_implied_is_kept_apart(toy):
    toy.M["map"].append({"id": "m9", "at": ["e1", "e2"], "act": "implies", "u": ["X"]})
    k = profile(toy)["linkage"]
    assert (k["counterfeit"], k["implied_false"]) == (0, 1)


def test_inert_true_claims_are_named(toy):
    toy.U["claims"].append(claim("blue"))
    toy.M["map"].append({"id": "m9", "at": ["e1"], "act": "states", "u": ["blue"]})
    assert leverage(toy)["blue"] == []


def test_threshold_moves_the_line(toy):
    toy.U["relations"][0]["status"] = "hypothesis"
    assert timeline(toy)[-1].answers["why_salty"] == "open"
    assert timeline(toy, "hypothesis")[-1].answers["why_salty"] == "licensed"
    assert I.RANK["hypothesis"] > I.RANK[I.WARRANTED]
