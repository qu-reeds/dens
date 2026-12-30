#!/usr/bin/env python3
"""Keep AI attribution out of Git metadata, pull request text and documentation footers.

  check.py range A..B        before a push: identities and messages of the commits, then the files at B
  check.py message < text    before a merge: the title and message it will use
  check.py ci                in Actions (.github/workflows/attribution.yml)

Exit 0: clean. Exit 1: a violation. Exit 2: something could not be read, which is never clean.

Research provenance is not attribution. Prose may name a model that annotated, drafted or reviewed
something: only trailers, session links, whole-line footers and AI identities are refused. Records
filed word for word under journal/ with "verbatim" in the file name are not scanned.
Adapted from lmmx/mibz2 and lmmx/upigz. Standard library only.
"""

import io
import json
import os
import re
import subprocess
import sys
import tarfile

OWNER = {
    ("Louis Maddox", "louismmx@gmail.com"),
    # GitHub's own merges and web edits
    ("Louis Maddox", "lmmx@users.noreply.github.com"),
    ("Louis Maddox", "2979452+lmmx@users.noreply.github.com"),
    ("lmmx", "lmmx@users.noreply.github.com"),
}
GITHUB = ("GitHub", "noreply@github.com")  # commits a merge or a web edit, never authors one

# A tool's name in full, so that a person called Claude Lemieux or Devina passes
AI = (
    r"(?:(?:openai|google|github|anthropic)\s+)?"
    r"(?:claude|chatgpt|gpt|codex|copilot|gemini|antigravity|cursor|devin|aider|(?:google-labs-)?jules|opus|sonnet|haiku)"
    r"(?:[\s-](?:code|cli|agent|ai|chat|codex|opus|sonnet|haiku|fable|pro|flash|v?\d[\w.-]*))*(?:\s*\[bot\]|:[\w.-]+|\s*\([^)]*\))?"
)
AI_NAME = re.compile(rf"{AI}|openai|anthropic", re.I)
BOT = r"[\w-]*(?:claude|codex|copilot|cursor|devin|gemini|jules)[\w-]*\[bot\]"
AI_EMAIL = re.compile(
    rf".*@(?:.*\.)?(?:anthropic|openai|cursor)\.com|(?:\d+\+)?(?:claude|codex|copilot|cursoragent|{BOT})@users\.noreply\.github\.com", re.I
)

TRAILER = re.compile(r"\W*(?:co-authored|co-developed|assisted|generated|made|signed-off)-(?:by|with):\s*([^<]*?)\s*(?:<([^>]*)>.*)?", re.I)
SESSION_TRAILER = re.compile(r"\W*(?:claude|codex|gemini|antigravity|cursor)-session:", re.I)
TOOL_LINK = re.compile(r"\]\(https?://(?:www\.)?(?:claude\.(?:com|ai)|cursor\.com|openai\.com|chatgpt\.com|antigravity\.google)\b", re.I)
# The verb is capitalised, or the line is a sentence about the change: a wrapped line of prose passes
MADE = re.compile(rf"(?:Generated|Created|Made|Written|This (?:PR|pull request|commit|change) was \w+) (with|by|using) (?i:{AI})\W*")
# A link to a session, in commits and pull requests. A journal's origin line may need one.
SESSION = re.compile(r"claude\.ai/(?:code|chat|share)/\w|chatgpt\.com/(?:c|codex|share)/\w|gemini\.google\.com/(?:app|share)/\w", re.I)
# GitHub starts no push or pull_request workflow for these, this check included
SKIP_CI = re.compile(r"\[(?:skip ci|ci skip|no ci|skip actions|actions skip)\]|^skip-checks:\s*true", re.I)

VERBATIM = re.compile(r"journal/(?:.*/)?[^/]*verbatim[^/]*")
FIXTURES = "tests/test_attribution.py"
SHA = re.compile(r"[0-9a-f]{40}")


class Unreadable(Exception):
    """The metadata could not be read, so nothing can be said of it."""


def run(*cmd, stdin=None):
    try:
        return subprocess.run(cmd, check=True, capture_output=True, input=stdin, encoding="utf8").stdout
    except (OSError, UnicodeDecodeError, subprocess.CalledProcessError) as e:
        raise Unreadable(f"{' '.join(cmd[:4])}: {e} {getattr(e, 'stderr', '') or ''}".strip()) from e


def is_ai(name, email=""):
    return bool(AI_NAME.fullmatch(name.strip()) or AI_EMAIL.fullmatch(email.strip()))


def footer(line, message=True):
    """Is the whole line a trailer or a footer that a tool appends?

    In a file (`message=False`) "Written by Claude" may be a byline or a table cell, which is
    provenance. There, "by" counts only with the tool's advertising link or its robot.
    """
    trailer = TRAILER.fullmatch(line.strip())
    if SESSION_TRAILER.match(line) or (trailer and is_ai(trailer[1], trailer[2] or "")):
        return True
    plain = re.sub(r"<[^>]+>|\(https?://[^)]*\)", "", line)
    plain = re.sub(r"[*_`\[\]]", "", plain).strip(" \t>#|~-🤖")
    made = MADE.fullmatch(plain)
    return bool(made and (message or made[1] != "by" or "🤖" in line or TOOL_LINK.search(line)))


def attributed(line):
    return bool(footer(line) or SESSION.search(line))


def text_problems(text):
    """A commit message, or a pull request's title or body."""
    return [f"AI attribution: {l.strip()}" for l in text.splitlines() if attributed(l)]


def message_problems(text):
    return text_problems(text) + [f"skips CI, and this check with it: {l.strip()}" for l in text.splitlines() if SKIP_CI.search(l)]


def strip(body):
    """The body without the footer at its end. Attribution anywhere else stays, and fails the check."""
    kept, found = body.splitlines(), False
    tail = lambda line: footer(line) or bool(re.fullmatch(r"\s*https?://\S+\s*", line) and SESSION.search(line))
    while kept and (kept[-1].strip() in ("", "---") or tail(kept[-1])):
        found |= tail(kept.pop())
    return "\n".join(kept) + ("\n" if kept else "") if found else body


def identity_problems(role, name, email, strict):
    who = f"{role} {name} <{email}>"
    if is_ai(name, email):
        return [f"AI identity: {who}"]
    known = (name, email) in OWNER or (role == "committer" and (name, email) == GITHUB)
    return [f"not the repository identity: {who}"] if strict and not known else []


def commit_problems(revs, strict=True):
    if run("git", "rev-parse", "--is-shallow-repository").strip() != "false":
        raise Unreadable("a shallow clone hides commits: fetch the full history")
    problems = []
    commits = run("git", "rev-list", revs, "--").split()
    for c in commits:
        fields = run("git", "show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", c).split("\0", 4)
        if len(fields) != 5:
            raise Unreadable(f"commit {c}: malformed metadata")
        an, ae, cn, ce, message = fields
        found = identity_problems("author", an, ae, strict) + identity_problems("committer", cn, ce, strict) + message_problems(message)
        problems += [f"commit {c[:12]}: {p}" for p in found]
    print(f"{len(commits)} commit(s) in {revs}")
    return problems


def file_problems(revision):
    """Footers in the text files of a commit, whatever the working tree or current directory."""
    root = run("git", "rev-parse", "--show-toplevel").strip()
    try:
        tar = subprocess.run(["git", "-C", root, "archive", revision], check=True, capture_output=True).stdout
        members = tarfile.open(fileobj=io.BytesIO(tar))
    except (OSError, subprocess.CalledProcessError, tarfile.TarError) as e:
        raise Unreadable(f"the files of {revision}: {e}") from e
    problems = []
    for m in members:
        if not m.isfile() or m.name == FIXTURES or VERBATIM.fullmatch(m.name):
            continue
        data = members.extractfile(m).read()
        if b"\0" in data:
            continue
        for i, line in enumerate(data.decode("utf8", "replace").splitlines(), 1):
            if footer(line, message=False):
                problems.append(f"{m.name}:{i}: AI attribution: {line.strip()}")
    return problems


def api(path, *args, stdin=None):
    try:
        return json.loads(run("gh", "api", path, *args, stdin=stdin))
    except ValueError as e:
        raise Unreadable(f"{path}: {e}") from e


def pull_problems(repo, number):
    """Strip a footer an integration appended to the body, then judge the live title and body."""
    path = f"repos/{repo}/pulls/{number}"
    pull = api(path)
    body = pull["body"] or ""
    if strip(body) != body:
        try:
            pull = api(path, "-X", "PATCH", "--input", "-", stdin=json.dumps({"body": strip(body)}))
            print("stripped the footer from the pull request body")
        except Unreadable as e:  # a fork's token can't edit: the footer is still there, and fails below
            print(f"::warning::could not edit the body: {e}")
    return [f"title: {p}" for p in message_problems(pull["title"])] + [f"body: {p}" for p in text_problems(pull["body"] or "")]


def ci(env):
    if env["EVENT"] == "pull_request":
        base, head = f"refs/remotes/origin/{env['BASE_REF']}", env["HEAD_SHA"]
        if not SHA.fullmatch(head):
            raise Unreadable(f"not a commit: {head!r}")
        # A fork's commits are other people's: there only an AI identity is refused.
        strict = env["HEAD_REPO"] == env["REPO"]
        return commit_problems(f"{base}..{head}", strict) + file_problems(head) + pull_problems(env["REPO"], int(env["PR"]))
    before, after = env["BEFORE"], env["GITHUB_SHA"]
    if not SHA.fullmatch(before) or not SHA.fullmatch(after):
        raise Unreadable(f"not a push range: {before!r}..{after!r}")
    revs = after if set(before) == {"0"} else f"{before}..{after}"
    return commit_problems(revs, strict=False) + file_problems(after)


def main(argv, env):
    try:
        if argv == ["ci"]:
            problems = ci(env)
        elif len(argv) == 2 and argv[0] == "range":
            problems = commit_problems(argv[1]) + file_problems(argv[1].rpartition("..")[2] or "HEAD")
        elif argv == ["message"]:
            text = sys.stdin.read()
            if not text.strip():
                raise Unreadable("the message is empty")
            problems = message_problems(text)
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (Unreadable, KeyError, TypeError, ValueError) as e:
        print(f"::error::could not be read, so the check fails: {e!r}")
        return 2
    for p in problems:
        print(f"::error::{p}")
    print("FAILED" if problems else "clean: no AI attribution")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ))
