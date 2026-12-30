"""Units, connectives, construction, agreement and redaction."""
import json
import subprocess
import sys

import pytest

from dens import construct, redact, inventory
from dens.agree import discourse, kappa, mapping
from dens.cli import problems
from dens.ingest import marked, missing, srt, timed_units
from dens.model import Case
from dens.parsers import from_tree
from dens.erst import check, parseval
from dens.signals import detect

from conftest import CASES, CORPUS, ROOT

SRT = """1
00:00:01,000 --> 00:00:03,000
The ice forms...

2
00:00:03,500 --> 00:00:05,000
...because it is cold. SHE SINGS

3
00:00:05,000 --> 00:00:06,000
WIND HOWLS

4
00:00:06,000 --> 00:00:08,000
<i>Then it melts.</i>
"""


def test_subtitles_keep_cue_times_and_text(tmp_path):
    f = tmp_path / "a.srt"
    f.write_text(SRT)
    cues, skipped = srt(f)
    assert skipped == 1 and len(cues) == 3
    u = timed_units(cues, lines=["The ice forms", "because it is cold. SHE SINGS", "Then it melts."])
    assert [(x["t"], x["t1"]) for x in u] == [(1.0, 3.0), (3.5, 5.0), (6.0, 8.0)]
    with pytest.raises(ValueError, match="line 2 departs"):
        timed_units(cues, lines=["The ice forms", "because it is very cold."])


def test_marked_prose_and_faithfulness():
    u = marked("One thing,\nso another.\n```\ncode\n```\n")
    assert [x["kind"] for x in u] == ["edu", "edu", "exhibit"]
    assert missing(u, "One thing, so another. code") == [] and missing(u, "One thing. code") == ["e1", "e2"]


def test_detector_knows_position():
    found = detect(["It was cold,", "so the sea froze.", "It was so cold."])
    assert [(d["edu"], d["text"]) for d in found] == [(2, "so")]


def test_parser_output_becomes_a_valid_graph():
    D = from_tree(["elaboration", "NS", "a", ["causal", "SN", "b", ["joint", "NN", "c", "d"]]])
    assert check(D, 4) == [] and parseval(D, D)["F"] == 1.0


def test_agreement(toy):
    assert discourse(toy.D, toy.D)["fine"] == {k: 1.0 for k in "SNRF"}
    assert kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0 and kappa([1, 0, 1, 0], [1, 1, 0, 0]) == 0.0
    B = {"map": [m for m in toy.M["map"] if m["id"] != "m5"]}
    assert mapping(toy.M, B)["differ"] == {"R2": ["implies", "-"]}


def test_a_plan_names_what_is_needed_in_order(toy):
    p = construct.plan(toy.U, toy.audience, [toy.Q["questions"][0]], "direct")
    said = [x for m in p["moves"] if m["act"] in ("state", "connect") for x in m["u"]]
    assert said.index("salty") < said.index("R2") and p["underivable"] == []
    assert construct.plan(toy.U, toy.audience, [{"id": "q", "text": "?", "goal": ["warm"]}])["underivable"] == ["warm"]


GOOD = "{freeze} The sea freezes.\n{no_salt} Ice holds no salt,\n{R1} so the water below is saltier.\n{R2} That makes it sink."


@pytest.mark.parametrize("prose, message", [
    (GOOD, None),
    (GOOD.replace("{R1}", "{salty}"), "carries no relation"),
    (GOOD.replace("{R2}", "{}"), "why_sink is open"),
    (GOOD.replace("{R1}", "{X}"), "contradicted in U"),
    (GOOD.replace("{no_salt}", "{}"), "never becomes available"),
])
def test_verify_holds_prose_to_the_graph(toy, prose, message):
    r = construct.verify(prose, toy.U, toy.audience, toy.Q["questions"][:2])
    assert r["ok"] if message is None else any(message in e for e in r["errors"]), r


def test_redaction_keeps_no_text():
    meta = {"id": "a", "units": [{"id": "e1", "text": "secret words", "sha256": "0", "t": 1.0}]}
    D = {"relations": [], "signals": [{"id": "g", "on": "r", "text": "secret", "edu": "e1", "start": 0, "end": 6}]}
    assert "secret" not in json.dumps([redact.redact_case(meta), redact.redact_D(D)])


def test_answering_a_question_left_to_the_reader_is_noticed(toy):
    toy.Q["questions"] = [{"id": "q", "text": "?", "kind": "transfer", "goal": ["sinks"]}]
    plan = construct.plan(toy.U, toy.audience, toy.Q["questions"])
    prose = "{freeze} The sea freezes.\n{no_salt} Ice holds no salt,\n{R1 salty R2} so the water below is saltier and will move.\n"
    held, told = (construct.verify(prose + end, toy.U, toy.audience, toy.Q["questions"], plan) for end in ("", "{sinks} It sinks.\n"))
    assert held["ok"] and told["ok"] and not held["warnings"] and any("leaves this to the reader" in w for w in told["warnings"])


def test_versions_share_the_world_and_not_the_reading(tmp_path):
    (tmp_path / "v1").mkdir()
    for name in ("U", "Q", "D", "M"):
        (tmp_path / f"{name}.json").write_text('{"from": "parent"}')
    (tmp_path / "v1/case.json").write_text('{"id": "v1", "units": []}')
    c = Case(tmp_path / "v1")
    assert c.U and c.Q and c.D is None and c.M is None


def test_publishing_withholds_notes_that_quote(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in/case.json").write_text(json.dumps({"id": "a", "units": [{"id": "e1", "text": "Every winter the bay turns white."}]}))
    (tmp_path / "in/M.json").write_text(json.dumps({"map": [{"note": "'the bay turns white' says so"}, {"note": "says it is icy"}]}))
    assert redact.publish(tmp_path / "in", tmp_path / "out") == 1
    out = (tmp_path / "out/M.json").read_text() + (tmp_path / "out/case.json").read_text()
    assert "winter" not in out and "turns white" not in out and "says it is icy" in out


def test_leaks_are_found(tmp_path):
    (tmp_path / "corpus/x").mkdir(parents=True)
    (tmp_path / "public").mkdir()
    (tmp_path / "corpus/x/a.srt").write_text(SRT + "\n5\n00:00:09,000 --> 00:00:10,000\nEvery winter the whole bay turns white\n")
    (tmp_path / "public/n.md").write_text("They say every winter, the whole bay turns white again.")
    assert redact.leaks(tmp_path / "public", tmp_path / "corpus")[0][2] == "every winter the whole bay turns white"


@pytest.mark.parametrize("path", CASES, ids=lambda p: p.name)
def test_committed_cases_are_valid(path):
    assert problems(Case(path)) == []


@pytest.mark.parametrize("path", sorted((ROOT / "cases").rglob("witness.json")), ids=lambda p: p.parent.name)
def test_every_executable_witness_passed(path):
    assert all(json.loads(path.read_text())["checks"].values())


def test_the_thread_ledger_is_anchored():
    L = json.loads((ROOT / "cases/mibz2-thread/ledger.json").read_text())
    items = [i for p in L["posts"] for i in p["items"]]
    assert len(L["posts"]) == 18 and len({i["id"] for i in items}) == len(items)
    for i in [*items, *L["omissions"]]:
        assert i["anchors"] and all({"file", "lines", "shows"} <= set(a) for a in i["anchors"])
    for i in items:
        assert i["status"] in inventory.STATUS and (i["kind"] == "claim" or i["type"] in inventory.U_TYPES and i["from"] and i["to"])
        assert i.get("note") or i["status"] in ("verified", "supported")


def test_the_banana_witness_reruns():
    d = ROOT / "cases/mibz2-post9"
    out = json.loads(subprocess.run([sys.executable, d / "witness.py"], capture_output=True, text=True, check=True).stdout)
    assert all(out["checks"].values()) and out["facts"]["entries"] == json.loads((d / "witness.json").read_text())["facts"]["entries"]


@pytest.mark.skipif(not CORPUS, reason="needs DENS_CORPUS, the private corpus checkout")
def test_no_protected_text_is_public():
    allow = {tuple(x) for x in json.loads((ROOT / "corpus/leak-allow.json").read_text())["allow"]}
    assert [h for h in redact.leaks(ROOT, CORPUS) if (h[0], h[2]) not in allow] == []
