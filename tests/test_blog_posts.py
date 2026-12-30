"""The site check accepts a filled-in blog template and rejects each way a post can drift."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_site", ROOT / "docs/scripts/check_site.py")
check_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_site)

NAME = "2027-01-04-a-lamp.md"
CARD = (
    '<a class="post-card" href="2027-01-04-a-lamp.md">'
    '<time class="post-card-date" datetime="2027-01-04">4 January 2027</time>'
    '<span class="post-card-title">A lamp &amp; a switch</span>'
    '<span class="post-card-dek">One closes the other.</span></a>'
)
FILL = {
    "[[TITLE]]": "A lamp & a switch",
    "[[DEK]]": "One closes the other.",
    "[[YYYY-MM-DD]]": "2027-01-04",
    "[[D Month YYYY]]": "4 January 2027",
    "[[OPENING]]": "Opening.",
    "[[SECTION]]": "Section",
    "[[BODY]]": "Body.",
    "[[RECORD]]": "Journal",
    "[[PATH]]": "journal/README.md",
}


def problems(tmp_path, monkeypatch, post=("", ""), card=CARD, name=NAME, nav=(NAME,)):
    text = (ROOT / "docs/blog-template.md").read_text()
    for key, value in FILL.items():
        text = text.replace(key, value)
    assert post[0] in text
    blog = tmp_path / "docs/site/blog"
    blog.mkdir(parents=True)
    (blog / name).write_text(text.replace(*post) if post[0] else text)
    (blog / "index.md").write_text(card)
    monkeypatch.setattr(check_site, "ROOT", tmp_path)
    pages = ["blog/index.md", *(f"blog/{n}" for n in nav)]
    found = []
    check_site.check_posts({"project": {"docs_dir": "docs/site", "nav": [{"Blog": pages}]}}, found)
    return found


def test_filled_template_passes(tmp_path, monkeypatch):
    assert problems(tmp_path, monkeypatch) == []


def test_brackets_and_curly_quotes_pass(tmp_path, monkeypatch):
    code = ("Body.", '```python\nedges = [["a", "b"], ["b", "c"]]\n```')
    assert problems(tmp_path, monkeypatch, post=code) == []
    quoted = ("closes the other", "“closes” the other")
    card = CARD.replace(*quoted)
    assert problems(tmp_path / "quoted", monkeypatch, post=quoted, card=card) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"post": ("Body.", "[[BODY]]")}, "placeholder"),
        ({"post": ("# A lamp & a switch", "# Another")}, "H1 differs"),
        ({"post": ("One closes the other.\n{:", "Other.\n{:")}, "dek differs"),
        ({"post": ('date: "2027-01-04"', 'date: "2027-01-05"')}, "front-matter date"),
        ({"post": (">4 January 2027<", ">5 January 2027<")}, "does not show the date"),
        ({"post": ("journal/README.md", "README.md")}, "research record"),
        ({"post": ("- [Journal](https://github.com/qu-reeds/dens/blob/master/journal/README.md)", "<!-- [Journal](https://github.com/qu-reeds/dens/blob/master/journal/README.md) -->")}, "research record"),
        ({"card": CARD + CARD}, "more than one card"),
        ({"card": ""}, "no card"),
        ({"card": CARD.replace("closes", "opens")}, "card dek"),
        ({"card": CARD.replace("switch", "bulb")}, "card title"),
        ({"card": CARD.replace(">4 J", ">3 J")}, "card date"),
        ({"card": CARD.replace("<time ", "<time  ")}, "not in the form"),
        ({"card": CARD + '<p class="post-none">None.</p>'}, "post-none"),
        ({"name": "2027-13-04-a-lamp.md"}, "not named"),
        ({"nav": ("2026-12-31-older.md", NAME)}, "newest first"),
    ],
)
def test_drift_is_reported(tmp_path, monkeypatch, change, expected):
    assert any(expected in p for p in problems(tmp_path, monkeypatch, **change))


def prose_check():
    spec = importlib.util.spec_from_file_location("check_prose", ROOT / "docs/scripts/check_prose.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("body", [
    "Inline $c_same$ and $$c_same$$ maths.",
    "~~~\nc_same\n~~~",
    "````\n```\nc_same\n```\n````",
    "<!-- c_same -->",
    'A <a href="../cases/#c_same">claim</a> and a [link][1].\n\n[1]: https://example.org/#c_same',
    "The `c_str` method.",
])
def test_ids_outside_prose_pass(body):
    assert prose_check().shorthand(f"{body}\n\n{body}\n\n" + "word " * 100)[0] == []


@pytest.mark.parametrize("body", ["So c_same holds.", "So `p_mix` holds.", "After ~~~ x, p_mix holds."])
def test_case_ids_in_prose_fail(body):
    assert "case IDs" in prose_check().shorthand(body + " word" * 100)[0][0]


def test_dek_entities_and_et_al_are_not_breaks():
    dek = ("A passage by Mann et al. Thompson read can state every fact and still omit the &ldquo;so&rdquo; "
           "that would connect them for an attentive reader.")
    ok, why = prose_check().dek_check(prose_check().prose_blocks(dek + "\n{: .post-dek }")[0])
    assert ok, why
