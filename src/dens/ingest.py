"""Turn sources into units with anchors: timed subtitles, or lines of marked prose."""
import re

from .model import sha
from .signals import EDGE, lexicon, tokens

END = re.compile(r"[.!?…][\"'”’)\]]*$")
CLAUSE = {"which", "who", "whose", "where", "that"}


def srt(path, start=None, end=None):
    """[(t0, t1, text)] for spoken cues. Sound cues and lyrics are dropped, and a note says how many."""
    raw = open(path, encoding="utf-8-sig").read().replace("\r", "")
    out, skipped = [], 0
    for block in re.split(r"\n\s*\n", raw):
        lines = block.strip().split("\n")
        i = next((k for k, l in enumerate(lines) if "-->" in l), None)
        if i is None:
            continue
        t0, t1 = (sum(float(x) * m for x, m in zip(p.strip().split()[0].replace(",", ".").split(":"), (3600, 60, 1)))
                  for p in lines[i].split("-->"))
        text = re.sub(r"<[^>]+>|\{\\[^}]*\}", "", " ".join(lines[i + 1:])).strip()
        if not text or "♪" in text or (len(text) > 3 and not re.search(r"[a-z]", text) and re.search("[A-Z]{3}", text)):
            skipped += bool(text)
            continue
        if (start is None or t0 >= start) and (end is None or t0 < end):
            out.append((t0, t1, text))
    return out, skipped


def segment(text):
    """Rule-based EDU boundaries (character offsets): sentence ends, then clauses opened by a form that
    is usually a DM when EDU-initial, or by a relative pronoun after a comma. A draft for correction."""
    toks, cuts, lex = tokens(text), [0], lexicon()
    for i in range(1, len(toks)):
        w, a, _ = toks[i]
        prev = toks[i - 1][0]
        if prev in EDGE and prev in ".!?…" and w not in EDGE:
            cuts.append(a)
        elif w.lower() in lex and lex[w.lower()]["p"]["i"] >= .75 and w.lower() not in ("and", "or", "as", "for") and i - 1 > 1:
            cuts.append(a)
        elif w.lower() in CLAUSE and prev == ",":
            cuts.append(a)
    return sorted(set(cuts))


def joined(cues):
    """One string over the cues, and the cue each character came from. Continuation dots at a cue break
    are dropped; nothing else is changed."""
    text, owner = "", []
    for k, (_, _, x) in enumerate(cues):
        x = re.sub(r"^(\.{2,3}|…)\s*", "", x)
        x = re.sub(r"(\.{3}|…)$", "", x) if k + 1 < len(cues) and re.match(r"^(\.{2,3}|…)", cues[k + 1][2]) else x
        x = (" " if text else "") + x
        text += x
        owner += [k] * len(x)
    return text, owner


def timed_units(cues, prefix="e", lines=None):
    """EDUs over joined cues. Each carries the start of the cue it begins in and the end of the cue it
    ends in: times are read off the cues, never interpolated.

    `lines` is a hand-corrected segmentation, one EDU a line. It may move boundaries and leave out the
    beginning or end, and nothing else: any other difference from the cues is an error."""
    text, owner = joined(cues)
    if lines is None:
        cuts = [*segment(text), len(text)]
        spans = list(zip(cuts, cuts[1:]))
    else:
        solid = [i for i, c in enumerate(text) if not c.isspace()]
        flat = "".join(text[i] for i in solid)
        want = ["".join(l.split()) for l in lines if l.strip()]
        at = flat.find("".join(want))
        if at < 0:
            k = next(k for k in range(1, len(want) + 1) if "".join(want[:k]) not in flat)
            raise ValueError(f"line {k} departs from the source: {lines[k - 1]!r}")
        spans = []
        for w in want:
            spans.append((solid[at], solid[at + len(w) - 1] + 1))
            at += len(w)
    out = []
    for a, b in spans:
        t = " ".join(text[a:b].split())
        if t:
            out.append(unit(f"{prefix}{len(out) + 1}", t, t=round(cues[owner[a]][0], 2), t1=round(cues[owner[b - 1]][1], 2)))
    return out


def marked(text, prefix="e"):
    """Units from marked prose: one EDU a line; a fenced block is one exhibit; `#` lines are comments."""
    out, fence, n = [], None, {"e": 0, "x": 0}

    def add(kind, t):
        k = "x" if kind == "exhibit" else prefix
        n[k] = n.get(k, 0) + 1
        out.append(unit(f"{k}{n[k]}", t, kind))
    for ln in text.splitlines():
        if ln.startswith("```"):
            if fence is None:
                fence = []
            else:
                add("exhibit", "\n".join(fence))
                fence = None
        elif fence is not None:
            fence.append(ln)
        elif ln.strip() and not ln.startswith("# "):
            add("edu", ln.strip())
    return out


def missing(units, source):
    """Units whose text is not in the source, ignoring whitespace. Empty when the units are faithful."""
    squash = lambda s: "".join(s.split())
    src = squash(source)
    return [u["id"] for u in units if squash(u["text"]) not in src]


def unit(uid, text, kind="edu", **more):
    return {"id": uid, "kind": kind, **more, "n": len(text.split()), "sha256": sha(text), "text": text}
