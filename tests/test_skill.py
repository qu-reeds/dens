"""Verify the distributed writing-agent skill stays concise, valid and aligned with the CLI."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "dens"
SKILL_MD = SKILL_DIR / "SKILL.md"


def _cli_subcommands():
    res = subprocess.run(
        [sys.executable, "-m", "dens.cli", "--help"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        check=True,
    )
    section = res.stdout.split("positional arguments:", 1)[1].split("options:", 1)[0]
    cmds = set(re.findall(r"^ {4}([a-z][a-z0-9-]*)\b", section, re.M))
    assert cmds, f"could not parse subcommands from dens --help:\n{res.stdout}"
    return cmds


def test_skill_frontmatter_links_and_packaging():
    text = SKILL_MD.read_text(encoding="utf8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must begin with YAML frontmatter"
    front = m.group(1)
    assert re.search(r"^name:\s*dens\s*$", front, re.M)
    assert re.search(r"^description:\s*", front, re.M)
    assert len(text.splitlines()) <= 260, "keep SKILL.md concise for ordinary drafting"

    for target in re.findall(r"\]\(([^)#]+)\)", text):
        if not target.startswith(("http://", "https://")):
            assert (SKILL_DIR / target).exists(), f"missing skill reference: {target}"

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))
    included = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    assert included.get("skills/dens") == "dens/skills/dens"
    assert included.get("runbook") == "dens/runbook"     # `dens packet` reads it


def test_skill_supported_commands_match_cli():
    text = SKILL_MD.read_text(encoding="utf8")
    row = next(ln for ln in text.splitlines() if ln.startswith("| **Installed (`master`)** |"))
    cmds_cell = row.split("|")[2]
    documented = {
        tok.split()[0]
        for tok in re.findall(r"`([^`]+)`", cmds_cell)
        if not tok.startswith("isanlp")
    }
    assert documented == _cli_subcommands()


def test_skill_committed_case_examples_run():
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    env.pop("DENS_CORPUS", None)

    def run(*args):
        return subprocess.run(
            [sys.executable, "-m", "dens.cli", *args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    plan_direct = run("plan", "cases/wend-catch", "--policy", "direct", "--questions", "q_same", "q_never")
    assert "R_same" in plan_direct and "R_never" in plan_direct

    plan_reveal = run("plan", "cases/wend-catch", "--policy", "reveal", "--explain", "c_same")
    assert "observe" in plan_reveal and "c_same" in plan_reveal

    verified = run("verify", "cases/wend-catch", "experiments/construct/wend-catch.v2.dens.md", "--planned")
    assert '"ok": true' in verified

    plain = run("plain", "experiments/construct/wend-catch.v2.dens.md")
    assert "{R_same" not in plain and "Catch the overwriting" in plain

    prof = run("profile", "cases/mibz2-post9/v053", "cases/mibz2-post9/v062")
    assert "mibz2-v053" in prof and "mibz2-v062" in prof

    assert "contradicted" in run("audit", "cases/mibz2-post9/v053")
    assert "warranted" in run("audit", "cases/mibz2-post9/v062")
    assert "end:" in run("timeline", "cases/mibz2-post9/v062", "--strict")


def _dens(*args, ok=True):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    env.pop("DENS_CORPUS", None)
    r = subprocess.run([sys.executable, "-m", "dens.cli", *map(str, args)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    return r.stdout + r.stderr


def test_every_command_in_the_writing_skills_exists_with_its_options():
    helps = {}
    seen = 0
    for skill in (SKILL_MD, ROOT / ".claude/skills/compose-with-dens/SKILL.md"):
        for block in re.findall(r"```bash\n(.*?)```", skill.read_text(encoding="utf8"), re.S):
            code = re.sub(r"#.*", "", block)
            code = re.sub(r"<[a-z]+>", "X", code)   # placeholders, not redirections
            for part in re.split(r"[\n|;()]|&&|<\(", code):
                words = shlex.split(part)
                if words[:1] != ["dens"]:
                    continue
                cmd = words[1:3] if words[1] in ("project", "pipeline") else words[1:2]
                text = helps.setdefault(tuple(cmd), _dens(*cmd, "--help"))
                for w in words:
                    if w.startswith("--"):
                        assert re.search(re.escape(w) + r"\b", text), f"{skill}: {part.strip()}: no option {w}"
                seen += 1
    assert seen > 20


def test_the_documented_loop_runs(tmp_path):
    """Set up, edit a tagged draft, read it, compare versions, then change a graph under its map."""
    piece = tmp_path / "piece"
    piece.mkdir()
    post = ROOT / "cases" / "mibz2-post9"
    for f in ("U.json", "Q.json", "audience.json"):
        shutil.copy(post / f, piece / f)
    (piece / "brief").mkdir()
    (piece / "brief" / "case.json").write_text('{"id": "brief", "units": []}')
    _dens("validate", piece)
    _dens("suggest", piece / "brief", "--brief")
    assert "R_why" in _dens("plan", piece / "brief", "--questions", "q_pack")

    # An edit to one tagged line shows in the difference, and every other line keeps its tags.
    wend = tmp_path / "wend"
    shutil.copytree(piece / "brief", wend / "brief")
    for f in ("U.json", "Q.json", "audience.json"):
        shutil.copy(ROOT / "cases" / "wend-catch" / f, wend / f)
    draft = (ROOT / "experiments/construct/wend-catch.v2.dens.md").read_text(encoding="utf8")
    (wend / "a.md").write_text(draft)
    (wend / "b.md").write_text(draft.replace("{R_same c_same}", "{}", 1))
    before = json.loads(_dens("verify", wend / "brief", wend / "a.md", "--planned"))
    after = json.loads(_dens("verify", wend / "brief", wend / "b.md", "--planned", ok=False))
    changed = {q for q in before["answers"] if before["answers"][q] != after["answers"][q]}
    assert "q_same" in changed and after["errors"]

    for new, old in (("v1", "v053"), ("v2", "v062")):
        (piece / new).mkdir()
        for f in ("case.json", "D.json", "M.json"):
            shutil.copy(post / old / f, piece / new / f)
        _dens("bind", piece / new)
    _dens("validate", piece)

    block = re.search(r"```json\n(\[\{\"op\".*?)```", SKILL_MD.read_text(encoding="utf8"), re.S)[1]
    ops = json.loads(block)
    ops[0]["objective"]["targets"] = {"questions": ["q_pack"]}
    ops[1]["objective"]["targets"] = {"claims": ["c_pack"]}
    ops[2]["objective"]["targets"] = {"forbid": ["X_enable"]}
    (piece / "objectives.json").write_text(json.dumps(ops))
    project = tmp_path / "piece.json"
    _dens("project", "migrate", piece, "--out", project)
    _dens("project", "update", project, "--ops", piece / "objectives.json")
    out = _dens("project", "compare", project, "v1", "v2")
    assert "objectives won  : a_to_b, late_reason, no_false_link" in out
    assert out == _dens("project", "compare", project, "v1", "v2")
    back = _dens("project", "compare", project, "v2", "v1")
    assert "CAPABILITY LOST : a_to_b" in back and "objectives lost : late_reason, no_false_link" in back
    assert "v2" in _dens("project", "sequence", project)    # the empty brief folder is no obstacle


    # A changed relation is refused until the entry on it is named as re-read.
    f = piece / "v2" / "D.json"
    D = json.loads(f.read_text(encoding="utf8"))
    next(r for r in D["relations"] if r["id"] == "r4")["rel"] = "causal-cause"
    f.write_text(json.dumps(D))
    _dens("audit", piece / "v2", ok=False)
    assert "r4" in _dens("bind", piece / "v2", "--rebind", ok=False)
    _dens("bind", piece / "v2", "--rebind", "--accept", "r4")
    _dens("audit", piece / "v2")
