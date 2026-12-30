"""Does every anchor in the ledger exist, and does every quotation match the published thread?

    python cases/mibz2-thread/check.py path/to/mibz2

Reads files at the ledger's commit. The film's banana example is recomputed by cases/mibz2-post9/witness.py.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

L = json.loads((Path(__file__).parent / "ledger.json").read_text(encoding="utf8"))
flat = lambda s: re.sub(r"\s+", " ", s)
files, bad = {}, []


def lines(commit, name):
    if (commit, name) not in files:
        r = subprocess.run(["git", "-C", sys.argv[1], "show", f"{commit}:{name}"], capture_output=True, text=True)
        files[commit, name] = None if r.returncode else r.stdout.splitlines()
    return files[commit, name]


def anchor(a, where):
    got = lines(a.get("commit", L["source"]["commit"]), a["file"])
    x, y = map(int, a["lines"].split("-"))
    if got is None or not 1 <= x <= y <= len(got):
        bad.append(f"{where}: {a['file']}:{a['lines']} does not exist")


thread = re.split(r"^## ", "\n".join(lines(L["source"]["commit"], L["source"]["file"])), flags=re.M)[1:]
for p in L["posts"]:
    for i in p["items"]:
        if flat(i["words"]) not in flat(thread[p["post"]]):
            bad.append(f"{i['id']}: not in post {p['post']}: {i['words']}")
        for a in i["anchors"]:
            anchor(a, i["id"])
for o in L["omissions"]:
    for a in o["anchors"]:
        anchor(a, f"omission, post {o['post']}")
print("\n".join(bad) or f"{sum(len(p['items']) for p in L['posts'])} entries and {len(L['omissions'])} omissions: every anchor and quotation is there")
print(dict(Counter((i["kind"], i["status"]) for p in L["posts"] for i in p["items"])))
sys.exit(bool(bad))
