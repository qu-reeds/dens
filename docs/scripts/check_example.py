"""Replay the README and guide in fresh directories using only the local CLI."""
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]


def replay(page):
    blocks = re.findall(r"^```bash\n(.*?)^```", page.read_text(), re.M | re.S)
    # The first block installs dens. Exercise the exact remaining example commands.
    commands = "\n".join(blocks[1:])
    with TemporaryDirectory() as folder:
        cwd = Path(folder)
        (cwd / "examples").symlink_to(ROOT / "examples", target_is_directory=True)
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("DENS_CORPUS", None)
        result = subprocess.run(
            ["bash", "-eu", "-c", 'dens() { "$DOCS_PYTHON" -m dens.cli "$@"; }\n' + commands],
            cwd=cwd, env=dict(env, DOCS_PYTHON=sys.executable), text=True, stdout=subprocess.PIPE,
            check=True,
        )
        packet = (cwd / "work/discourse.md").read_text()
        assert (ROOT / "runbook/discourse.md").read_text().strip() in packet
        assert "[2] e2: so the lamp lit." in packet
        assert "## U" in (cwd / "work/map.md").read_text()
        output = " ".join(result.stdout.split())
        for expected in (
            "8 True", "2 EDUs DUMQ text", "r1 causal-result warranted switch",
            "now licensed: why", "why licensed: Why did the lamp light?", "1/1",
            '"lost":', '"why:lamp"',
        ):
            assert expected in output, (page, expected)
    print(f"{page.relative_to(ROOT)} example passed")


if __name__ == "__main__":
    for source in ("README.md", "docs/site/getting-started/index.md"):
        replay(ROOT / source)
