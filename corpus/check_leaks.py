#!/usr/bin/env python3
"""Refuse protected corpus text in the repository or the built site (CONTRIBUTING.md, "Protected text").

  check_leaks.py --corpus ../dens-corpus                  the files of HEAD
  check_leaks.py --corpus ../dens-corpus --range A..B     and every file version and message those commits add
  check_leaks.py --corpus ../dens-corpus site             and a built directory
  --show                                                  print the words found. Never in public: CI refuses it.

It fails closed. A missing, incomplete or altered corpus is exit 2, and so is a file it can't read. A leak is exit 1.
A leak is a run of six words shared with a protected source (dens.redact), read across line breaks, markup and
escapes, or any text at all in a protected case's units and signals, however short.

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
    return corpus_grams(corpus, N)


def readings(text):
    """The text as written, and as a browser or a JSON reader would show it."""
    yield text
    plain = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
    plain = html.unescape(re.sub(r"\\[nrt]", " ", plain))
    yield re.sub(r"<[^>]*>", " ", plain)
    yield re.sub(r"<[^>]*>|[*_`]|\u00ad|\u200b", "", plain)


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


def blobs(names):
    """[(name, bytes)] for {object: name}"""
    if not names:
        return
    out, at = git("cat-file", "--batch", stdin="\n".join(names).encode()), 0
    for sha, name in names.items():
        end = out.index(b"\n", at)
        kind, size = out[at:end].split()[1:]
        at = end + 1 + int(size) + 1
        if kind == b"blob":
            yield name, out[end + 1:at - 1]


def committed(revisions):
    """[(name, bytes)]: the files of HEAD, then what the range adds, deleted since or not"""
    names = {}
    for entry in filter(None, git("ls-tree", "-r", "-z", "--full-tree", "HEAD").decode().split("\0")):
        meta, path = entry.split("\t", 1)
        if meta.split()[1] == "blob":
            names.setdefault(meta.split()[2], path)
    if revisions:
        for line in git("rev-list", "--objects", "--no-object-names", revisions, "--").decode().split():
            names.setdefault(line, f"an earlier version of a file, git object {line[:12]}")
        for commit in git("rev-list", revisions, "--").decode().split():
            yield f"the message of commit {commit[:12]}", git("show", "-s", "--format=%B", commit)
    yield from blobs(names)


def built(folder):
    root = Path(folder)
    files = [p for p in sorted(root.rglob("*")) if p.is_file()]
    if not files:
        raise Unreadable(f"nothing to check in {folder}")
    return ((f"{root.name}/{p.relative_to(root)}", p.read_bytes()) for p in files)


def bare(name, data):
    """Text in the units or signals of a protected case, which must have none."""
    if not name.startswith("cases/") or not name.endswith(".json"):
        return False
    obj = json.loads(data)
    if not isinstance(obj, dict):
        return False
    return any("text" in item for key in ("units", "signals") for item in obj.get(key, []) if isinstance(item, dict))


def problems(corpus, revisions=None, folders=(), show=False):
    if revisions and git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise Unreadable("a shallow clone hides commits: fetch the full history")
    protected = bank(corpus)
    allow = {phrase for _, phrase in json.loads((ROOT / "corpus/leak-allow.json").read_text(encoding="utf8"))["allow"]}
    head = dict(committed(None))
    private = {n.rpartition("/")[0] for n, d in head.items() if n.startswith("cases/") and n.endswith("/case.json")
               and (json.loads(d).get("source") or {}).get("repo") == "qu-reeds/dens-corpus"}
    found, count = [], 0
    for source in [committed(revisions), *map(built, folders)]:
        for name, data in source:
            count += 1
            hits = {h for h in runs(decode(name, data), protected) if h not in allow}
            if hits:
                found.append(f"{name}: {len(hits)} run(s) of protected text" + (": " + " | ".join(sorted(hits)) if show else ""))
            if name.rpartition("/")[0] in private and (name.endswith("/edus.txt") or bare(name, data)):
                found.append(f"{name}: a protected case holds the text of its units or signals")
    return count, found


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
