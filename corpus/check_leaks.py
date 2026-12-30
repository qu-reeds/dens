#!/usr/bin/env python3
"""Refuse protected corpus text in the repository or the built site (CONTRIBUTING.md, "Protected text").

  check_leaks.py --corpus ../dens-corpus                  the files of HEAD
  check_leaks.py --corpus ../dens-corpus --range A..B     and every file version and message those commits add
  check_leaks.py --corpus ../dens-corpus site             and a built directory
  --show                                                  print the words found. Never in public: CI refuses it.

It fails closed. A missing, incomplete or altered corpus is exit 2, and so is a file it can't read. A leak is exit 1.
A leak is a run of six words shared with a protected source (dens.redact), read across line breaks, markup and
escapes, or any unit, signal or other text field in a protected case, however short.

It can't see a paraphrase, a translation, pictures or sound, a run of under six words elsewhere, or a pull
request's title and body.
"""

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dens.redact import corpus_grams, words  # noqa: E402

N = 6
# Formats that hold no prose. Anything else that isn't UTF-8 fails.
OPAQUE = {".gif", ".ico", ".jpg", ".jpeg", ".png", ".webp", ".woff", ".woff2"}


class Unreadable(Exception):
    """Something could not be read, so nothing can be said of it."""


def git(*args, stdin=None):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, input=stdin)
    if done.returncode:
        raise Unreadable(f"git {args[0]}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def bank(corpus):
    """The protected runs, once every source in the manifest is there and unaltered."""
    manifest = json.loads((ROOT / "corpus/manifest.json").read_text(encoding="utf8"))
    sources = [s for setting in manifest["settings"].values() if setting["rights"].startswith("protected") for s in setting["sources"]]
    if not sources:
        raise Unreadable("the manifest names no protected sources")
    for s in sources:
        try:
            data = (Path(corpus) / s["file"]).read_bytes()
        except OSError as e:
            raise Unreadable(f"the corpus is missing {s['file']}: {e.strerror}") from e
        if hashlib.sha256(data).hexdigest() != s["sha256"]:
            raise Unreadable(f"{s['file']} in the corpus is not the version in corpus/manifest.json")
    listed = {s["file"] for s in sources}
    for kind in ("*/*.srt", "*/*.txt", "*/*.scenes.md"):  # what corpus_grams reads
        for f in Path(corpus).glob(kind):
            if f.relative_to(corpus).as_posix() not in listed:
                raise Unreadable(f"{f.relative_to(corpus)} is in the corpus and not in corpus/manifest.json")
    return corpus_grams(corpus, N)


def readings(text):
    """The text as written, and as a browser or a JSON reader would show it."""
    yield text
    plain = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
    plain = html.unescape(re.sub(r"\\[nrt]", " ", plain))
    yield re.sub(r"<[^>]*>", " ", plain)
    yield re.sub(r"<[^>]*>|[*_`]|\u00ad|\u200b", "", plain)
    yield unquote(re.sub(r"\]\([^)]*\)|\[\^[^\]]*\]|<[^>]*>|[*_`\[]", "", plain))  # links and footnote marks
    yield re.sub(r"<[^>]*>", " ", unquote(plain))


def runs(text, protected):
    """The longest runs of protected words in any reading of the text."""
    found = set()
    for reading in dict.fromkeys(readings(text)):
        w, k = words(reading), 0
        while k <= len(w) - N:
            if tuple(w[k:k + N]) in protected:
                end = k + N
                while end < len(w) and tuple(w[end - N + 1:end + 1]) in protected:
                    end += 1
                found.add(" ".join(w[k:end]))
                k = end
            else:
                k += 1
    return found


def decode(name, data):
    if Path(name).suffix.lower() in OPAQUE:
        return ""
    try:
        return data.decode("utf8")
    except UnicodeDecodeError as e:
        raise Unreadable(f"{name} is not UTF-8 text, so it can't be checked") from e


def blobs(files):
    """[(path, bytes)] for [(path, object)]. One object can have many paths, and each is checked."""
    objects = list(dict.fromkeys(sha for _, sha in files))
    out, at, data = git("cat-file", "--batch", stdin="".join(f"{o}\n" for o in objects).encode()), 0, {}
    for sha in objects:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        data[sha], at = out[end + 1:end + 1 + size], end + size + 2
    return [(path, data[sha]) for path, sha in files]


def tree(revision, *paths):
    """[(path, object)] for the files of a commit"""
    entries = [e.split("\t", 1) for e in git("ls-tree", "-r", "-z", "--full-tree", revision, "--", *paths).decode().split("\0") if e]
    return [(path, meta.split()[2]) for meta, path in entries if meta.split()[1] == "blob"]


def changed(revisions):
    """[(path, object)] for every version of a file that a commit or merge in the range wrote"""
    log = git("log", "-m", "--raw", "--no-renames", "--no-abbrev", "-z", "--format=", revisions, "--").decode()
    fields = [f.strip("\n") for f in log.split("\0") if f.strip("\n")]
    if len(fields) % 2:
        raise Unreadable("the changes in the range could not be parsed")
    pairs = ((meta.split(), path) for meta, path in zip(fields[::2], fields[1::2]))
    return list(dict.fromkeys((path, m[3]) for m, path in pairs if m[4] != "D" and m[1] != "160000"))


def committed(revisions):
    """[(path, bytes, note)]: the files of HEAD, then what the range adds, deleted since or not"""
    now = tree("HEAD")
    for path, data in blobs(now):
        yield path, data, ""
    if revisions:
        for commit in git("rev-list", revisions, "--").decode().split():
            yield f"the message of commit {commit[:12]}", git("show", "-s", "--format=%B", commit), ""
        seen = set(now)
        for path, data in blobs([f for f in changed(revisions) if f not in seen]):
            yield path, data, " (an earlier version)"


def built(folder):
    root = Path(folder)
    files = [p for p in sorted(root.rglob("*")) if p.is_file()]
    if not files:
        raise Unreadable(f"nothing to check in {folder}")
    return ((f"{root.name}/{p.relative_to(root)}", p.read_bytes(), "") for p in files)


def parse(path, data):
    try:
        return json.loads(data)
    except ValueError as e:
        raise Unreadable(f"{path} is not JSON: {e}") from e


def is_protected(path, data):
    case = parse(path, data)
    return (case.get("source") or {}).get("repo") == "qu-reeds/dens-corpus" or str(case.get("rights", "")).startswith("protected")


def bare(path, data):
    """Does this file of a protected case hold its words? Only the questions, which are ours, may have text."""
    if not path.endswith(".json"):
        return path.endswith((".txt", ".md", ".srt", ".vtt"))

    def text(o):
        if isinstance(o, dict):
            return any(k == "text" and isinstance(v, str) or text(v) for k, v in o.items())
        return isinstance(o, list) and any(map(text, o))

    obj = parse(path, data)
    if isinstance(obj, dict):
        if any(not isinstance(item, dict) for key in ("units", "signals") for item in obj.get(key, [])):
            return True
        obj = {k: v for k, v in obj.items() if k != "questions"}
    return text(obj)


def problems(corpus, revisions=None, folders=(), show=False):
    if revisions and git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise Unreadable("a shallow clone hides commits: fetch the full history")
    protected = bank(corpus)
    allow = {tuple(a) for a in json.loads((ROOT / "corpus/leak-allow.json").read_text(encoding="utf8"))["allow"]}
    sources = [item for source in [committed(revisions), *map(built, folders)] for item in source]
    # A case is protected if any version of it was, the one before the range included
    cases = [(p, d) for p, d, _ in sources if p.startswith("cases/") and p.endswith("/case.json")]
    if revisions:
        cases += [(p, d) for p, d in blobs(tree(revisions.partition("..")[0], "cases")) if p.endswith("/case.json")]
    private = tuple({p.rpartition("/")[0] + "/" for p, d in cases if is_protected(p, d)})
    found = []
    for path, data, note in sources:
        hits = {h for h in runs(decode(path, data), protected) if (path, h) not in allow}
        if hits:
            found.append(f"{path}{note}: {len(hits)} run(s) of protected text" + (": " + " | ".join(sorted(hits)) if show else ""))
        if private and path.startswith(private) and bare(path, data):
            found.append(f"{path}{note}: a protected case holds its own text")
    return len(sources), found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", default=os.environ.get("DENS_CORPUS"))
    ap.add_argument("--range")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("folders", nargs="*")
    a = ap.parse_args(argv)
    try:
        if not a.corpus:
            raise Unreadable("no corpus: give --corpus or set DENS_CORPUS")
        if a.show and os.environ.get("CI"):
            raise Unreadable("--show would print protected text in a public log")
        count, found = problems(a.corpus, a.range, a.folders, a.show)
    except (Unreadable, OSError, ValueError, KeyError) as e:
        print(f"::error::not checked, so it fails: {e}")
        return 2
    for p in found:
        print(f"::error::{p}")
    print(f"{count} files and messages checked, {len(found)} with protected text")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
