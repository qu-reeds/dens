"""corpus/check_leaks.py, with an invented corpus."""

import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("check_leaks", Path(__file__).parents[1] / "corpus/check_leaks.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

SAID = "Every winter the whole bay turns white"
SRT = f"1\n00:00:01,000 --> 00:00:03,000\n{SAID}\n"
CASE = {"source": {"repo": "qu-reeds/dens-corpus"}, "units": [{"id": "e1", "n": 2}]}


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    for role in ("AUTHOR", "COMMITTER"):
        env |= {f"GIT_{role}_NAME": "t", f"GIT_{role}_EMAIL": "t@example.org"}

    class World:
        root, corpus, site = tmp_path / "dens", tmp_path / "private", tmp_path / "site"

        def write(self, name, data):
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data if isinstance(data, bytes) else data.encode())

        def git(self, *args):
            return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True, env=env).stdout.strip()

        def commit(self, message="c", **files):
            for name, data in files.items():
                self.write({"page": "docs/page.md"}.get(name, name), data)
            self.git("add", "-A")
            self.git("commit", "-q", "--allow-empty", "-m", message)

        def check(self, *args):
            code = check.main(["--corpus", str(self.corpus), *args])
            self.out = capsys.readouterr().out
            return code

    w = World()
    monkeypatch.setattr(check, "ROOT", w.root)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("DENS_CORPUS", raising=False)
    (w.corpus / "x").mkdir(parents=True)
    (w.corpus / "x/a.srt").write_text(SRT)
    source = {"file": "x/a.srt", "sha256": hashlib.sha256(SRT.encode()).hexdigest()}
    w.write("corpus/manifest.json", json.dumps({"settings": {"x": {"rights": "protected; private", "sources": [source]}}}))
    w.write("corpus/leak-allow.json", json.dumps({"allow": []}))
    w.write("cases/x/case.json", json.dumps(CASE))
    w.git("init", "-q", "-b", "master")
    w.commit()
    w.git("tag", "base")
    return w


def test_clean(world):
    assert world.check("--range", "base..HEAD") == 0


@pytest.mark.parametrize("text", [
    f"They say {SAID.lower()}.",
    "Every winter\nthe whole bay\nturns white",
    "<p>Every <em>winter</em> the wh<b>ole</b> bay turns&nbsp;white</p>",
    "Every **winter** the _whole_ bay turns white",
    json.dumps({"a": "Every winter\nthe whole bay turns white"}),
    json.dumps(SAID.split()),
])
def test_a_leak_is_found_and_not_repeated(world, text):
    world.commit(page=text)
    assert world.check() == 1
    assert "docs/page.md" in world.out and "winter" not in world.out
    assert world.check("--show") == 1 and "winter" in world.out


def test_show_is_refused_in_ci(world, monkeypatch):
    monkeypatch.setenv("CI", "true")
    world.commit(page=SAID)
    assert world.check("--show") == 2 and "winter" not in world.out


def test_a_deleted_leak_and_a_message_are_found(world):
    world.commit(page=SAID)
    world.commit(page="gone")
    assert world.check() == 0
    assert world.check("--range", "base..HEAD") == 1
    world.git("reset", "-q", "--hard", "base")
    world.commit(message=SAID)
    assert world.check("--range", "base..HEAD") == 1


def test_a_built_site_is_checked(world):
    world.site.mkdir()
    assert world.check(str(world.site)) == 2  # an empty build is not a clean one
    (world.site / "index.html").write_text(f"<p>{SAID.replace(' ', '</span> <span>')}</p>")
    assert world.check(str(world.site)) == 1


@pytest.mark.parametrize("change", [
    {"cases/x/case.json": json.dumps({**CASE, "units": [{"id": "e1", "text": "It sinks."}]})},
    {"cases/x/D.json": json.dumps({"signals": [{"id": "g1", "text": "so"}]})},
    {"cases/x/edus.txt": "It sinks."},
])
def test_short_text_in_a_protected_case_is_found(world, change):
    world.commit(**change)
    assert world.check() == 1 and "sinks" not in world.out


def test_a_coincidence_can_be_allowed(world):
    world.commit(page=SAID, **{"corpus/leak-allow.json": json.dumps({"allow": [["docs/page.md", SAID.lower()]]})})
    assert world.check() == 0


def test_it_fails_closed(world):
    assert check.main([]) == 2
    assert world.check("--range", "nowhere..HEAD") == 2
    world.commit(**{"docs/notes.bin": b"\xff\xfe\x00"})
    assert world.check() == 2
    world.git("reset", "-q", "--hard", "base")
    (world.corpus / "x/a.srt").write_text(SRT + "\n")
    assert world.check() == 2
    (world.corpus / "x/a.srt").unlink()
    assert world.check() == 2
