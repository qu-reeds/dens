"""Keep protected text out of the public repository, and check that it stayed out."""
import re
from pathlib import Path

from . import binding
from .model import CaseError, read, write

WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def redact_case(meta):
    """The public copy of case.json: ids, times, lengths and hashes, without the text."""
    return {**meta, "units": [{k: v for k, v in u.items() if k != "text"} for u in meta["units"]]}


def redact_D(D):
    """Signals keep type and offsets; the words they point at are dropped."""
    return {**D, "signals": [{k: v for k, v in s.items() if k != "text"} for s in D.get("signals", [])]}


def words(text):
    return WORD.findall(text.lower().replace("’", "'"))


def grams(text, n):
    w = words(text)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def corpus_grams(corpus, n=6):
    out = set()
    root = Path(corpus)
    for f in [*root.glob("*/*.srt"), *root.glob("*/*.txt"), *root.glob("*/*.scenes.md")]:
        t = f.read_text(encoding="utf-8-sig")
        if f.suffix == ".srt":
            t = "\n".join(l for l in t.splitlines() if "-->" not in l and not l.strip().isdigit())
            t = re.sub(r"<[^>]+>|\{\\[^}]*\}", "", t)
        if f.name.endswith(".scenes.md"):
            t = "\n".join(c for l in t.splitlines() if l.startswith("|") for c in l.split("|"))
        out |= grams(t, n)
    return out


def leaks(public, corpus, n=6):
    """[(file, line, words)] for every run of n words shared with the protected sources."""
    bank, hits = corpus_grams(corpus, n), []
    if not bank:
        raise ValueError(f"no protected sources found under {corpus}")
    for f in sorted(Path(public).rglob("*")):
        if not f.is_file() or any(p.startswith(".") and p != ".github" or p in ("__pycache__", "work", "node_modules") for p in f.relative_to(public).parts):
            continue
        try:
            text = f.read_text(encoding="utf8")
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            w = words(line)
            k = 0
            while k <= len(w) - n:
                if tuple(w[k:k + n]) in bank:
                    j = k + n
                    while j < len(w) and tuple(w[j - n + 1:j + 1]) in bank:
                        j += 1
                    hits.append((str(f.relative_to(public)), i, " ".join(w[k:j])))
                    k = j
                k += 1
    return hits


WITHHELD = "[quotes the text; see the private copy]"


def scrub(obj, bank, n=4):
    """Replace every string that shares a run of n words with the text by a marker."""
    if isinstance(obj, dict):
        return {k: scrub(v, bank, n) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v, bank, n) for v in obj]
    return WITHHELD if isinstance(obj, str) and grams(obj, n) & bank else obj


def publish(private_case, public_case, n=4):
    """Write the public, text-free half of a privately annotated case. Returns how many strings were withheld."""
    src, dst, held = Path(private_case), Path(public_case), 0
    bank = grams("\n".join(u.get("text", "") for u in read(src / "case.json")["units"]), n)
    for f in sorted(src.glob("*.json")):
        obj = read(f)
        if f.name == "units.json":
            continue
        if f.name == "case.json":
            obj = redact_case(obj)
        elif f.name.startswith("D"):
            obj = redact_D(obj)
        obj = scrub(obj, bank, n)
        held += str(obj).count(WITHHELD)
        write(dst / f.name, obj)
    for f in sorted(src.glob("M*.json")):
        # Withholding text changes D's digest. A map that fits the private graph is recorded against its public copy
        rec = (M := read(f)).get("graph") or {}
        if rec.get("sha256"):
            if why := binding.file_problem(M, read(src / rec["file"]) if (src / rec["file"]).exists() else None, name=rec["file"]):
                raise CaseError(f"{f}: {why}")
            pub = read(dst / f.name)
            write(dst / f.name, {**pub, "graph": {**rec, "sha256": binding.file_digest(read(dst / rec["file"]))}})
    return held
