"""Build blinded reader packets: one Wend condition and one post-9 condition for each reader.

    python experiments/readers/build.py WEND_CLONE MIBZ2_CLONE OUT_DIR

Every reader gets the same lead-in (the tutorial down to the passage; posts 1 to 8). `none` stops there, so it is the
baseline the audience file describes. `fluent` is the original with sentences added that carry connectives and no reason,
to the length of `built`.
"""
import re
import subprocess
import sys
from pathlib import Path

from dens import construct, packets
from dens.model import Case, read, write

ROOT = Path(__file__).resolve().parents[2]
wend, mibz2, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
show = lambda repo, ref: subprocess.run(["git", "-C", repo, "show", ref], capture_output=True, text=True, check=True).stdout

lead = "\n".join(show(wend, "9fbaece:docs/site/tutorial/taxi-dataset.md").splitlines()[4:218])
posts = show(mibz2, "29ce1ebc82:research/explainer-film/SOCIAL.md")
first = posts[posts.index("## 1. "):posts.index("## 9. ")]
thread = "\n\n".join(f"{n}. {t.strip()}" for n, t in re.findall(r"^## (\d+)\. .*?\n\n```text\n(.*?)```", first, re.S | re.M))

w = Case(ROOT / "cases/wend-catch")
original = packets.text_block(w, numbered=False)
FLUENT = {
    "so one can overwrite the other.": "This matters because a job that writes files has to be safe, so it is worth checking. Since mistakes like this are easy to miss, a clear answer is useful, and therefore it helps to ask early.",
    "It assumes ordinary values, of Python's builtin types.": "Because the answer is definite, you can rely on it, and so the good version is the one to use. As a result, the rest of the job can be built on it with confidence.",
    "and so any of the three may add to January.": "Because joining depends on splitting, the order of the steps matters, so it is important to get it right. That is why a list like this is so helpful.",
    "and nothing has run yet.": "Since the check comes first, problems are found sooner, and therefore the whole job is more dependable.",
}
fluent = original
for after, more in FLUENT.items():
    assert fluent.count(after) == 1, after
    fluent = fluent.replace(after, after + "\n" + more)
built = construct.plain((ROOT / "experiments/construct/wend-catch.dens.md").read_text(encoding="utf8"))
WEND = {"none": None, "original": original, "fluent": fluent, "built": built}
POST = {"none": None} | {v: packets.text_block(Case(ROOT / "cases/mibz2-post9" / v), numbered=False) for v in ("v053", "v058", "v062")}

sit_w = "You are a Python programmer reading a tutorial. This is its beginning:\n\n<lead-in>\n" + lead + "\n</lead-in>\n\nThe text below, if there is one, comes next."
sit_p = "You are a programmer reading a thread of short posts about how a decompression library works. These are its first eight posts:\n\n<lead-in>\n" + thread + "\n</lead-in>\n\nThe text below, if there is one, is post 9."
qw, qp = w.Q["questions"], read(ROOT / "cases/mibz2-post9/Q.json")["questions"]
key = {}
for i in range(12):
    a, b = list(WEND)[i % 4], list(POST)[(i + i // 4) % 4]
    r = f"reader{i + 1:02}"
    key[r] = {"wend": a, "post9": b}
    (out / f"{r}.md").parent.mkdir(parents=True, exist_ok=True)
    (out / f"{r}.md").write_text(packets.reader([(sit_w, WEND[a], qw), (sit_p, POST[b], [{**q, "id": f"p_{q['id'][2:]}"} for q in qp])]), encoding="utf8")
write(out / "key.json", key)
n = lambda t: sum(len(l.split()) for l in re.sub(r"```.*?```", "", t or "", flags=re.S).splitlines())
print({k: n(t) for k, t in WEND.items()}, {k: n(t) for k, t in POST.items()}, key)
