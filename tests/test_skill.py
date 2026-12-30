"""Verify the distributed writing-agent skill stays concise, valid and aligned with the CLI."""

import os
import re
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
