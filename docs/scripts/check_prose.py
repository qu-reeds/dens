#!/usr/bin/env python3
"""Check a blog post's sentences, summary line and shorthand. Adapted from lmmx/mibz2.

    python3 docs/scripts/check_prose.py [docs/site/blog/POST.md ...] [--all]

With no post named, it checks every post in docs/site/blog/. It exits with 1 if a dek, the
reader gate or a title fails.

**The dek** (the line under the title) must be one well-built sentence, neither a pile of
fragments nor a primer: 16 to 28 words, at most one internal break (comma, colon, semicolon,
dash or parenthesis), at most two figures, and Flesch reading ease from 35 to 70.

**The reader gate** counts internal shorthand in the body, per 1,000 words, without figures,
code blocks, display maths or the closing record list. A post fails with more than 25 inline
code spans, 5 numbers set as code or 10 pull-request references. The claim and relation IDs of the
cases in cases/ (`c_same`, `p_mix`) are never allowed in the prose, as code or bare: say what the
claim says.

**The title** names one finding, so it fails if it lists three or more things.

**The body's sentences** are reported and don't fail. One is flagged when it has more than 25
words, or a load of 5 or more, where each comma, colon, semicolon, dash, parenthesis and number
adds one. The target is at most 15% flagged. --all lists every flagged sentence.

It measures form. Whether an explanation works is a reader's judgement.
"""

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BLOG = ROOT / "docs" / "site" / "blog"
LONG, HEAVY = 25, 5
DEK_WORDS = (16, 28)
DEK_BREAKS, DEK_FIGURES = 1, 2
DEK_FLESCH = (35, 70)
MAX_FLAGGED = 0.15
MAX_CODE, MAX_NUMCODE, MAX_REFS = 25, 5, 10  # per 1,000 words
# As docs/blog-template.md closes a post
RECORD = '<div class="post-record"'
FRONT = re.compile(r"\A---\n.*?\n---\n", re.S)
# Not prose: comments, figures, code blocks and display maths
BLOCKS = [re.compile(p, re.S | re.M) for p in (
    r"<!--.*?-->", r"^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[`~]*[ \t]*$", r"<pre.*?</pre>",
    r"<figure.*?</figure>", r"<svg.*?</svg>", r"\$\$.*?\$\$")]
# Inline maths by pymdownx.arithmatex's rule: no space inside the dollars
MATHS = re.compile(r"(?<!\\)\$(?!\s)[^$\n]+?(?<!\s)\$")


def case_ids():
    """Every claim and relation ID in the public cases."""
    graphs = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "cases").rglob("U.json")]
    return {x["id"] for g in graphs for part in ("claims", "relations") for x in g.get(part, [])}


def without_blocks(text):
    """A post's text up to its closing record, without front matter and what isn't prose."""
    text = FRONT.sub("", text)
    for pattern in BLOCKS:
        text = pattern.sub(" ", text)
    return text.partition(RECORD)[0]


def gate_body(text):
    """The body the reader gate counts.

    No front matter, figures, code blocks, display maths or record list; links keep their text.
    """
    text = MATHS.sub(" ", without_blocks(text))
    text = re.sub(r"^ {0,3}\[[^\]]+\]:.*$", "", text, flags=re.M)  # link definitions
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", " ", text))


def shorthand(text):
    """The reader gate's counts for a post: (problems, summary)."""
    body = gate_body(text)
    n = len(re.findall(r"[A-Za-z0-9]+", body))
    per_k = 1000 / max(n, 1)
    code = re.findall(r"`[^`\n]+`", body)
    numcode = [c for c in code if re.fullmatch(r"`[~≈<>+−-]?[\d.,]+\s*(?:%|ms|s|MB|GB|MiB|KiB|GiB|×|x)?`", c)]
    plain = re.sub(r"`[^`\n]+`", " ", body)
    refs = re.findall(r"(?<![\w&])#\d{1,5}\b", plain) + [c for c in code if re.search(r"#\d{1,5}", c)]
    refs += re.findall(r"\bPRs? \d{1,5}\b", plain)
    ids = sorted(case_ids() & set(re.findall(r"(?<![\w/.-])[A-Za-z]\w*_\w+", body)))
    rates = (("inline code spans", len(code) * per_k, MAX_CODE),
             ("numbers set as code", len(numcode) * per_k, MAX_NUMCODE),
             ("PR or issue references", len(refs) * per_k, MAX_REFS))
    problems = [f"{name} {r:.1f} per 1,000 words, over {lim}" for name, r, lim in rates if r > lim]
    if ids:
        problems.append(f"case IDs in the prose: {', '.join(ids)}")
    summary = ", ".join(f"{name} {r:.1f}/1k" for name, r, _ in rates)
    return problems, summary


def title_of(text):
    """The post's front-matter title, or None."""
    m = re.search(r'^title: "(.*)"$', text, re.M)
    return m.group(1) if m else None


def title_problem(text):
    """A post's title that lists three or more things (two commas or more)."""
    t = title_of(text)
    if t is None:
        return None
    return f"the title lists {t.count(',') + 1} things; name one finding" if t.count(",") >= 2 else None


def prose_blocks(text):
    """The dek, and the body's paragraphs and list items as plain text."""
    text = without_blocks(text)
    dek, blocks = None, []
    for block in re.split(r"\n\s*\n", text):
        lines = [line for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        is_dek = lines[-1].strip() == "{: .post-dek }"
        if not is_dek and lines[0].lstrip().startswith(("|", "#", "<", "{:", ">")):
            continue
        if lines[-1].strip() in ("{: .post-kicker }", "{: .post-meta }"):
            continue
        lines = [line for line in lines if not line.strip().startswith(("{:", "|", "<"))]
        body = " ".join(re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", line) for line in lines)
        body = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", body)  # links: keep the text
        body = re.sub(r"`[^`]*`", "X", body)
        body = MATHS.sub("X", body)
        body = html.unescape(re.sub(r"[*_]{1,2}", "", body))
        if is_dek:
            dek = body
        elif body.strip():
            blocks.append(body)
    return dek, blocks


def sentences(block):
    block = re.sub(r"\bet al\.", "et al", block)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Za-z0-9\"“(])", block.strip())
    return [p.strip() for p in parts if len(p.split()) >= 3]


def words(s):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.%-]*", s)


def breaks(s):
    return len(re.findall(r"[,;:—–]|\s-\s|\(", s))


def figures(s):
    return len(re.findall(r"(?<![A-Za-z])\d+(?:[.,]\d+)*%?(?![A-Za-z])", s))


def load(s):
    return breaks(s) + figures(s)


def syllables(w):
    w = w.lower().strip(".'’%")
    if not w or w[0].isdigit():
        return 2
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def flesch(sents):
    ws = [w for s in sents for w in words(s)]
    if not sents or not ws:
        return 0.0
    syl = sum(syllables(w) for w in ws)
    return 206.835 - 1.015 * len(ws) / len(sents) - 84.6 * syl / len(ws)


def dek_check(dek):
    ds = sentences(dek) or [dek]
    n, b, f, fl = len(words(dek)), breaks(dek), figures(dek), flesch(ds)
    problems = []
    if len(ds) != 1:
        problems.append(f"{len(ds)} sentences, not 1")
    if not DEK_WORDS[0] <= n <= DEK_WORDS[1]:
        problems.append(f"{n} words, not {DEK_WORDS[0]}-{DEK_WORDS[1]}")
    if b > DEK_BREAKS:
        problems.append(f"{b} breaks, more than {DEK_BREAKS}")
    if f > DEK_FIGURES:
        problems.append(f"{f} figures, more than {DEK_FIGURES}")
    if not DEK_FLESCH[0] <= fl <= DEK_FLESCH[1]:
        problems.append(f"reading ease {fl:.0f}, not {DEK_FLESCH[0]}-{DEK_FLESCH[1]}")
    summary = f"{n} words, {b} break(s), {f} figure(s), reading ease {fl:.0f}"
    return not problems, summary + ("; " + "; ".join(problems) if problems else "")


def check(path, show_all=False):
    """Print one post's report. True if nothing failed."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    dek, blocks = prose_blocks(text)
    sents = [s for b in blocks for s in sentences(b)]
    scored = [(len(words(s)), load(s), s) for s in sents]
    flagged = [x for x in scored if x[0] > LONG or x[1] >= HEAVY]
    share = len(flagged) / max(len(scored), 1)
    print(path)
    print(f"  body: {len(scored)} sentences, {len(flagged)} flagged ({share:.0%}; target at most "
          f"{MAX_FLAGGED:.0%}), reading ease {flesch(sents):.0f}")
    dek_ok, why = dek_check(dek) if dek else (False, "none found")
    print(f"  dek: {'PASS' if dek_ok else 'FAIL'} ({why})")
    problems, summary = shorthand(text)
    print(f"  reader gate: {'FAIL' if problems else 'PASS'} ({'; '.join([summary, *problems])})")
    title = title_problem(text)
    if title:
        print(f"  title: FAIL ({title})")
    worst = sorted(flagged, key=lambda x: (x[1], x[0]), reverse=True)
    for n, pieces, s in worst if show_all else worst[:8]:
        print(f"  [{n} words, load {pieces}] {s[:200]}{'…' if len(s) > 200 else ''}")
    return dek_ok and not problems and not title


def main():
    """Check the posts named, or all of them."""
    args = sys.argv[1:]
    posts = [a for a in args if a != "--all"]
    posts = posts or [p for p in sorted(BLOG.glob("*.md")) if p.name != "index.md"]
    if not posts:
        print("no blog posts to check")
    return 0 if all([check(p, "--all" in args) for p in posts]) else 1


if __name__ == "__main__":
    sys.exit(main())
