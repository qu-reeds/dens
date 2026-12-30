"""The annotation pages are drawn from the public records, and fail closed on protected text."""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_annotations", ROOT / "docs/scripts/build_annotations.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


@pytest.fixture
def skate(tmp_path, monkeypatch):
    """A copy of the protected skate case that a test may damage."""
    monkeypatch.setattr(build, "ROOT", tmp_path)
    return Path(shutil.copytree(ROOT / "cases/bp3-e05-skate", tmp_path / "cases/bp3-e05-skate"))


def change(path, edit):
    obj = json.loads(path.read_text())
    edit(obj)
    path.write_text(json.dumps(obj))


def test_every_case_with_a_discourse_graph_is_drawn():
    made = build.fragments(ROOT / "cases")
    assert sum(n.endswith(".tree.html") for n in made) == len(list((ROOT / "cases").rglob("D.json")))
    assert sum(n.endswith(".graph.html") for n in made) == len(list((ROOT / "cases").rglob("U.json")))


@pytest.mark.parametrize("file, edit", [
    ("case.json", lambda c: c["units"][4].update(text="invented words")),
    ("D.json", lambda d: d["signals"][0].update(text="invented")),
    # Losing the rights line must not open a case that comes from the private corpus.
    ("case.json", lambda c: (c.pop("rights"), c["units"][4].update(text="invented words"))),
])
def test_text_in_a_protected_case_stops_the_build(skate, file, edit):
    change(skate / file, edit)
    with pytest.raises(build.Protected):
        build.fragments(skate.parent)


@pytest.mark.parametrize("rights", ["Protected: private", "private corpus only", "ask first", ""])
def test_any_statement_of_rights_protects_a_case(skate, rights):
    change(skate / "case.json", lambda c: (c.update(rights=rights, source={}), c["units"][4].update(text="invented words")))
    with pytest.raises(build.Protected):
        build.fragments(skate.parent)


@pytest.mark.parametrize("quoted", ["“…pale", "'...pale'", "`pale`", "«pale»", "„pale“", "‹pale›", '" pale "', "' pale '"])
def test_every_kind_of_quotation_mark_is_recognised(quoted):
    assert build.note({"protected": True}, f"it says {quoted} here").startswith("<em")
    plain = "the rock's holes, the reviewers' view"
    assert build.note({"protected": True}, plain) == plain


def test_units_without_text_need_a_reason(skate):
    change(skate / "case.json", lambda c: (c.pop("rights"), c.update(source={"repo": "elsewhere"})))
    with pytest.raises(build.Protected):
        build.fragments(skate.parent)


def test_a_note_that_quotes_the_narration_is_withheld(skate):
    change(skate / "D.json", lambda d: d["notes"].append({"on": "r1", "alt": "joint-list", "why": "the words 'pale zebra' lead"}))
    change(skate / "M.json", lambda m: m["map"][0].update(note="“pale zebra” says so"))
    made = "".join(build.fragments(skate.parent).values())
    assert "zebra" not in made and build.WITHHELD in made


def test_the_private_corpus_is_never_read(skate, tmp_path, monkeypatch):
    before = build.fragments(skate.parent)
    units = json.loads((skate / "case.json").read_text())["units"]
    held = tmp_path / "corpus/annotations/bp3-e05-skate/units.json"
    held.parent.mkdir(parents=True)
    held.write_text(json.dumps({"units": [{"id": u["id"], "text": "pale zebra"} for u in units]}))
    monkeypatch.setenv("DENS_CORPUS", str(tmp_path / "corpus"))
    assert build.fragments(skate.parent) == before


def test_public_words_are_escaped_and_signals_marked():
    unit = {"id": "e1", "text": "a < b so c"}
    case = {"path": ROOT, "protected": False, "D": {"signals": [{"id": "g1", "edu": "e1", "text": "so"}]}}
    assert build.edu(case, unit) == "<samp>a &lt; b <mark>so</mark> c</samp>"


def test_a_cycle_in_the_grounded_graph_is_laid_out():
    rel = lambda i, a, b: {"id": i, "premises": [a], "conclusion": b}
    at, routes, _ = build.layout({"relations": [rel("R1", "c1", "c2"), rel("R2", "c2", "c1")]})
    assert set(at) >= {"R1", "R2", "c1", "c2"} and len(set(at.values())) == len(at)
    assert {edge for edge, _ in routes} == {("c1", "R1"), ("R1", "c2"), ("c2", "R2"), ("R2", "c1")}
    assert [edge for edge, route in routes if route is None] == [("R2", "c1")]
