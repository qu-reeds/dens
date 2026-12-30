#!/usr/bin/env python3
"""Find where a blog post drops its reader in medias res. Adapted from lmmx/mibz2.

    python3 docs/scripts/link_audit.py docs/site/blog/<post>.md

It reports three things, for the link-and-gloss skill (.claude/skills/link-and-gloss/SKILL.md):

1. **Used before it is explained.** A term the post defines in bold (**term**) or names in a
   heading, but uses earlier in the prose, with the line of first use and the line of the
   definition.
2. **Explained elsewhere, not linked here.** A term that another post or page of the site defines (in its title,
   its headings or its bold terms), used in this post with no link on the paragraph of its first
   use. Each comes with the posts that explain it, so the writer can link the right one.

3. **Outside work named but not linked.** A paragraph that names a project, paper, essay,
   theorem, book, film or person's work, or sets a title in italics, but carries no
   link to it. A named outside source is a reference the reader can't follow without a link.

The site's own pages count as explanations too: a term that the Model or Construction page defines
needs a link at first use as much as one from an earlier essay.

Figures, code, front matter and the closing record list are skipped. The report is a worklist, not a
verdict: a common word can match by accident, and the writer decides what each line needs (a link
at first use, a gloss beside it, or nothing).
"""

import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
# dens's own vocabulary, which its pages explain without setting it in bold
OWN = {
    "eRST": "model.md", "discourse graph": "model.md", "warrant": "model.md", "warranted": "model.md",
    "counterfeit": "model.md", "licensed": "model.md", "disclosed": "model.md", "fixed point": "model.md",
}
STOP = {
    "the", "a", "an", "and", "or", "of", "in", "on", "to", "for", "with", "by", "is", "are", "it",
    "what", "how", "why", "where", "when", "this", "that", "from", "at", "as", "be", "not", "its",
    "our", "we", "one", "two", "three", "new", "first", "next", "more", "less", "faster", "slower",
}


def prose(text):
    """The post's prose paragraphs as (line number, text), skipping figures, code and the footer."""
    lines = text.splitlines()
    out, skip, fence = [], False, False
    body_start = 0
    if lines and lines[0] == "---":
        body_start = lines.index("---", 1) + 1
    for i, line in enumerate(lines[body_start:], start=body_start + 1):
        if line.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if "<figure" in line:
            skip = True
        if skip:
            if "</figure>" in line:
                skip = False
            continue
        if 'class="post-record"' in line:
            break
        out.append((i, line))
    return out


def terms_defined(text):
    """Bold terms and heading phrases a post defines."""
    found = set()
    for m in re.finditer(r"\*\*([^*\n]{2,60}?)\*\*", text):
        t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m.group(1)).strip(" .,:;")
        if t:
            found.add(t)
    for m in re.finditer(r"^#{1,3} (?:\d+\.\s*)?(.+)$", text, re.M):
        found.add(m.group(1).strip())
    return found


def key(term):
    words = [w for w in re.findall(r"[\w₁'’-]+", term.lower()) if w not in STOP]
    return " ".join(words)


def index_other_pages(skip, here):
    """Terms other pages explain, as they word them: bold terms, headings and short titles.

    A single word is kept if it is bold and long enough to be a term, or a name. Dates and
    numbers are not terms."""
    idx = {term.lower(): {page} for term, page in OWN.items()}
    for p in sorted(SITE.rglob("*.md")):
        if p.resolve() == skip or p.relative_to(SITE).as_posix() in ("index.md", "blog/index.md"):
            continue
        t = p.read_text()
        title = re.search(r'^title: "(.*)"$', t, re.M)
        names = {re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m.group(1)).strip(" .,:;")
                 for m in re.finditer(r"\*\*([^*\n]{2,60}?)\*\*", t)}
        bold = set(names)
        names |= {m.group(1).strip() for m in re.finditer(r"^#{2,3} (.+?)(?: *\{.*\})?$", t, re.M)}
        if title:
            names.add(title.group(1).split(":")[0])
        for n in names:
            n = re.sub(r"^(?:the|an?) ", "", n, flags=re.I)
            if not n or n[0].isdigit():
                continue
            words = key(n).split()
            single = len(n.split()) == 1
            acronym = bool(re.fullmatch(r"[a-z]?[A-Z0-9]{2,}", n))
            # a single word counts only if it is a name: capitalised mid-sentence in this post
            name = single and bool(re.search(r"[a-z,;] " + re.escape(n.capitalize()) + r"\b", here))
            proper = acronym or name or (single and n in bold and n.isalpha() and len(n) >= 6)
            if ((2 <= len(words) <= 4 and len(n.split()) <= 5) or proper) and len(n) >= 3:
                idx.setdefault(n.lower(), set()).add(p.relative_to(SITE).as_posix())
    return idx


def main(path):
    path = Path(path)
    text = path.read_text()
    paras = prose(text)
    joined = [(n, l) for n, l in paras]

    def first_use(term):
        pat = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.I)
        for n, l in joined:
            if pat.search(re.sub(r"\]\([^)]*\)", "]", l)):
                return n, l
        return None, None

    print(f"# Link audit: {path.name}\n")
    print("## 1. Used before it is explained\n")
    hits = 0
    for t in sorted(terms_defined(text)):
        if len(t) < 3 or len(t.split()) > 5:
            continue
        defn = next((n for n, l in joined if f"**{t}" in l or re.match(rf"#+ (\d+\.\s*)?{re.escape(t)}", l)), None)
        use, _ = first_use(t)
        if defn and use and use < defn:
            hits += 1
            print(f"- `{t}`: first used at line {use}, explained at line {defn}")
    if not hits:
        print("- none")
    print("\n## 2. Explained on another page, not linked at first use here\n")
    idx = index_other_pages(path.resolve(), text)
    hits = 0
    for k, posts in sorted(idx.items()):
        if k in STOP or len(k) < 4:
            continue
        n, line = first_use(k)
        if not n:
            continue
        para = [l for m, l in joined if abs(m - n) <= 2]
        line = next(l for m, l in joined if m == n)
        # linked if the paragraph links one of the explaining pages, or the line of first use
        # links anything (the writer may have chosen a better page than the index suggests)
        linked = any(p.removeprefix("blog/") in " ".join(para) for p in posts) or "](" in line
        if not linked:
            hits += 1
            print(f"- `{k}` (line {n}): explained in {', '.join(sorted(posts)[:3])}")
    if not hits:
        print("- none")
    print("\n## 3. Outside work named but not linked in its paragraph\n")
    hits = outside_unlinked(joined)
    for n, found, head in hits:
        print(f"- line {n}: {', '.join(found)}: \"{head}…\"")
    if not hits:
        print("- none")


OUTSIDE = [
    # a kind of outside work, named
    re.compile(r"\b(?:project|paper|preprint|essay|repository|corpus|parser|documentary|book|theorem)\b", re.I),
    # an italic title, *Like This*
    re.compile(r"(?<![*\w])\*[A-Z][^*\n]{2,60}\*(?!\*)"),
    # an author in parentheses, (Bach, Black ...)
    re.compile(r"\((?:[A-Z][a-zà-ÿ’'-]+(?:,| and)\s?){2,}"),
    # names that stand for their work
    re.compile(r"\b(?:Rhetorical Structure Theory|e?RST|GUM|Lean|Mann and Thompson|Zeldes|Grice|"
               r"Toulmin|Kintsch|Blue Planet|Attenborough)\b"),
]


def paragraphs(joined):
    """Consecutive prose lines grouped into paragraphs, as (first line number, text)."""
    out, cur, start = [], [], None
    for n, l in joined:
        if l.strip() == "" or l.startswith("#") or l.startswith("|"):
            if cur:
                out.append((start, " ".join(cur)))
            cur, start = [], None
            continue
        if start is None:
            start = n
        cur.append(l.strip())
    if cur:
        out.append((start, " ".join(cur)))
    return out


def outside_unlinked(joined):
    """Each outside work or name at its first mention, if no paragraph up to there links it."""
    hits, linked = [], set()
    for n, p in paragraphs(joined):
        found = {m.group(0).strip("*( ").lower() for rx in OUTSIDE for m in rx.finditer(p)}
        if "](http" in p:
            linked |= found
            continue
        new = sorted(found - linked)
        if new:
            hits.append((n, new, p[:90]))
            linked |= found  # report each once
    return hits


if __name__ == "__main__":
    main(sys.argv[1])
