#!/usr/bin/env python3
"""Check that every experiment's contract came first and has not changed since (CONTRIBUTING.md, "Experiments").

For each experiments/**/CONTRACT.md in the history of HEAD:
  - the commit that added it added nothing else, so its place in the history is its own;
  - the file is still there, word for word.
This shows the order of commits. It can't show that nobody looked at data before committing.

Exit 0: all hold. Exit 1: one doesn't. Exit 2: the history could not be read. Standard library only.
"""

import subprocess
import sys

CONTRACTS = ":(top,glob)experiments/**/CONTRACT.md"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, encoding="utf8").stdout


def added():
    """{path: the first commit that added it}"""
    out = git("log", "--reverse", "--topo-order", "--no-renames", "--diff-filter=A", "--name-only", "-z", "--format=commit %H", "HEAD", "--", CONTRACTS)
    first, commit = {}, None
    for field in filter(None, (f.strip("\n") for f in out.split("\0"))):
        if field.startswith("commit "):
            commit = field.split()[1]
        else:
            first.setdefault(field, commit)
    return first


def problems():
    if git("rev-parse", "--is-shallow-repository").strip() != "false":
        raise ValueError("a shallow clone hides commits: fetch the full history")
    first = added()
    now = set(filter(None, git("ls-tree", "-r", "-z", "--name-only", "--full-tree", "HEAD", "experiments").split("\0")))
    found = [f"{p}: added by a merge, so no commit shows when it was written" for p in now if p.endswith("/CONTRACT.md") and p not in first]
    for path, commit in first.items():
        others = [p for p in git("show", "--no-renames", "--format=", "--name-only", "-z", commit).split("\0") if p and p != path]
        if others:
            found.append(f"{path}: {commit[:12]} adds it together with {len(others)} other file(s), such as {others[0]}")
        if path not in now:
            found.append(f"{path}: added in {commit[:12]} and since removed")
        elif git("rev-parse", f"{commit}:{path}") != git("rev-parse", f"HEAD:{path}"):
            found.append(f"{path}: edited since {commit[:12]}. Restore it and record the change in AMENDMENTS.md")
    return len(first), found


def main():
    try:
        count, found = problems()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(f"::error::the history could not be read: {e} {getattr(e, 'stderr', '') or ''}")
        return 2
    for p in found:
        print(f"::error::{p}")
    print(f"{count} contract(s), {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
