"""Replay the README and guide in fresh directories using only the local CLI."""
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]


def replay(page, *, skip_install=False):
    """Execute the public examples with a fresh work directory for each page."""
    blocks = re.findall(r"^```bash\n(.*?)^```", page.read_text(), re.M | re.S)
    # Skip installation on pages that start with a checkout or venv.
    commands = "\n".join(blocks[1:] if skip_install else blocks)
    with TemporaryDirectory() as folder:
        cwd = Path(folder)
        for name in ("examples", "cases", "experiments", "series"):
            (cwd / name).symlink_to(ROOT / name, target_is_directory=True)
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("DENS_CORPUS", None)
        result = subprocess.run(
            ["bash", "-eu", "-c", 'dens() { "$DOCS_PYTHON" -m dens.cli "$@"; }\n' + commands],
            cwd=cwd, env=dict(env, DOCS_PYTHON=sys.executable), text=True, stdout=subprocess.PIPE,
            check=True,
        )
        output = " ".join(result.stdout.split())
        if not skip_install:
            return output
        packet = (cwd / "work/discourse.md").read_text()
        assert (ROOT / "runbook/discourse.md").read_text().strip() in packet
        assert "[2] e2: so the lamp lit." in packet
        assert "## U" in (cwd / "work/map.md").read_text()
        for expected in (
            "8 True", "2 EDUs DUMQ text", "r1 causal-result warranted switch",
            "now licensed: why", "why licensed: Why did the lamp light?", "1/1",
            '"lost":', '"why:lamp"',
        ):
            assert expected in output, (page, expected)
    return output


if __name__ == "__main__":
    for source in ("README.md", "docs/site/getting-started/index.md"):
        replay(ROOT / source, skip_install=True)
        print(f"{source} example passed")
    for page in ("cases/proof-sheet", "construct", "cases", "model"):
        output = replay(ROOT / f"docs/site/{page}.md")
        if page in ("cases/proof-sheet", "cases"):
            assert "r3 causal-result contradicted X_enable" in output
            assert "r4 causal-result warranted R_fit" in output
        if page == "construct":
            assert '"ok": true' in output and "wend-catch-built2" in output
        print(f"{page} commands passed")
