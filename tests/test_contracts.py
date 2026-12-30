"""experiments/check_contracts.py, against real repositories."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

CHECK = Path(__file__).parents[1] / "experiments/check_contracts.py"
CONTRACT = "experiments/reveal/CONTRACT.md"


@pytest.fixture
def repo(tmp_path):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    for role in ("AUTHOR", "COMMITTER"):
        env |= {f"GIT_{role}_NAME": "t", f"GIT_{role}_EMAIL": "t@example.org"}

    class Repo:
        path = tmp_path / "r"

        def git(self, *args):
            subprocess.run(["git", *args], cwd=self.path, check=True, capture_output=True, env=env)

        def commit(self, **files):
            for name, text in files["files"].items():
                p = self.path / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.unlink() if text is None else p.write_text(text)
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "c")

        def check(self, cwd="."):
            done = subprocess.run([sys.executable, CHECK], cwd=self.path / cwd, capture_output=True, text=True, env=env)
            return done.returncode, done.stdout

    r = Repo()
    r.path.mkdir()
    r.git("init", "-q", "-b", "master")
    r.commit(files={"README.md": "r"})
    return r


def test_a_frozen_contract_passes(repo):
    assert repo.check()[0] == 0
    repo.commit(files={CONTRACT: "predict"})
    repo.commit(files={"experiments/reveal/results.json": "{}", "experiments/reveal/AMENDMENTS.md": "late"})
    assert repo.check() == (0, "1 contract(s), 0 problem(s)\n")


def test_a_merged_branch_keeps_the_order(repo):
    repo.git("checkout", "-q", "-b", "topic")
    repo.commit(files={CONTRACT: "predict"})
    repo.commit(files={"experiments/reveal/results.json": "{}"})
    repo.git("checkout", "-q", "master")
    repo.commit(files={"other": "x"})
    repo.git("merge", "-q", "--no-ff", "-m", "m", "topic")
    assert repo.check()[0] == 0


def test_a_contract_committed_with_results_fails(repo):
    repo.commit(files={CONTRACT: "predict", "experiments/reveal/results.json": "{}"})
    code, out = repo.check()
    assert code == 1 and "together with" in out


@pytest.mark.parametrize("text, why", [("predict what happened", "edited"), (None, "removed")])
def test_a_changed_contract_fails(repo, text, why):
    repo.commit(files={CONTRACT: "predict"})
    repo.commit(files={CONTRACT: text})
    code, out = repo.check()
    assert code == 1 and why in out
    assert repo.check("experiments" if text else ".")[0] == 1


def test_a_shallow_clone_fails(repo):
    repo.commit(files={CONTRACT: "predict"})
    repo.git("clone", "-q", "--depth", "1", f"file://{repo.path}", "shallow")
    assert repo.check("shallow")[0] == 2
