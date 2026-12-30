#!/usr/bin/env python3
"""Check that every experiment's contract came first and never changed (CONTRIBUTING.md, "Experiments").

For each experiments/**/CONTRACT.md anywhere in the history of HEAD:
  - the commit that added it added nothing else, and the experiment's folder was empty before it;
  - no commit or merge since has edited, replaced or removed it, even for a while.
This shows the order of commits in that folder. It can't see data kept elsewhere, or never committed.

A contract that broke the rule stays broken, since published history isn't rewritten. Listing it in
experiments/contract-exceptions.json, as {"path": "reason"}, turns the failure into a warning that
the experiment is exploratory.

Exit 0: all hold. Exit 1: one doesn't. Exit 2: the history could not be read. Standard library only.
"""

import json
import subprocess
import sys
from collections import defaultdict

CONTRACTS = ":(top,glob)experiments/**/CONTRACT.md"
EXCEPTIONS = "experiments/contract-exceptions.json"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, encoding="utf8").stdout


def fields(text):
    return [f.strip("\n") for f in text.split("\0") if f.strip("\n")]


def changes():
    """{path: [(commit, is a merge, status, mode, blob)]}, oldest first, with merges compared to every parent"""
    log = git("log", "--reverse", "--topo-order", "--full-history", "-m", "--raw", "--no-renames", "--no-abbrev", "-z",
              "--format=commit %H %P", "HEAD", "--", CONTRACTS)
    out, commit, merge, change = defaultdict(list), None, False, None
    for f in fields(log):
        if f.startswith("commit "):
            _, commit, *parents = f.split()
            merge = len(parents) > 1
        elif f.startswith(":"):
            change = f.split()
        else:
            out[f].append((commit, merge, change[4], change[1], change[3]))
    return out


def files(commit, folder=""):
    return fields(git("ls-tree", "-r", "-z", "--name-only", "--full-tree", commit, *([folder] if folder else [])))


def contract_problems(path, history):
    folder, found = path.rpartition("/")[0] + "/", []
    for commit, merge, status, mode, _ in history:
        if status == "D":
            found.append(f"removed in {commit[:12]}")
        elif status != "A":
            found.append(f"edited in {commit[:12]}. Record a change in AMENDMENTS.md instead")
        elif mode != "100644":
            found.append(f"not a regular file in {commit[:12]}")
    added = [c for c, merge, status, *_ in history if status == "A" and not merge]
    if not added:
        found.append("added by a merge, so no commit shows when it was written")
    if len({blob for _, _, status, _, blob in history if status == "A"}) > 1:
        found.append("added more than once, with different words")
    for commit in added:
        others = [p for p in fields(git("show", "--no-renames", "--format=", "--name-only", "-z", commit)) if p != path]
        if others:
            found.append(f"{commit[:12]} adds it together with {len(others)} other file(s), such as {others[0]}")
        parent = git("rev-list", "--parents", "-n1", commit).split()[1:]
        before = files(parent[0], folder) if parent else []
        if before:
            found.append(f"{commit[:12]} adds it to a folder that already held {before[0]}")
    return list(dict.fromkeys(found))


def main():
    try:
        if git("rev-parse", "--is-shallow-repository").strip() != "false":
            raise ValueError("a shallow clone hides commits: fetch the full history")
        history, now = changes(), files("HEAD")
        excused = json.loads(git("show", f"HEAD:{EXCEPTIONS}")) if EXCEPTIONS in now else {}
        found = {p: contract_problems(p, h) for p, h in sorted(history.items())}
        for p in now:
            if p.startswith("experiments/") and p.rpartition("/")[2].lower() == "contract.md" and p not in history:
                found[p] = ["must be named CONTRACT.md"]
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(f"::error::the history could not be read: {e} {getattr(e, 'stderr', '') or ''}")
        return 2
    broken = 0
    for path, problems in found.items():
        for p in problems:
            print(f"::warning::{path}: {p}. Exploratory: {excused[path]}" if excused.get(path) else f"::error::{path}: {p}")
            broken += not excused.get(path)
    print(f"{len(found)} contract(s), {broken} problem(s)")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
