"""Load, resolve and validate a case directory. JSON on disk, plain dicts in memory."""
import hashlib
import json
import os
from pathlib import Path

from . import inventory as I


class CaseError(ValueError):
    pass


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _digest(D):
    from .binding import file_digest                          # binding imports this module
    return file_digest(D)


def read(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)


def write(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(dumps(obj) + "\n", encoding="utf8")


def dumps(obj, width=150):
    """Indented JSON that keeps any value fitting on one line on one line, so diffs stay readable."""
    def go(x, ind):
        flat = json.dumps(x, ensure_ascii=False)
        if len(flat) + ind <= width or not isinstance(x, (dict, list)) or not x:
            return flat
        pad = " " * (ind + 1)
        if isinstance(x, dict):
            body = ",\n".join(f"{pad}{json.dumps(k, ensure_ascii=False)}: {go(v, ind + 1)}" for k, v in x.items())
            return "{\n" + body + "\n" + " " * ind + "}"
        return "[\n" + ",\n".join(pad + go(v, ind + 1) for v in x) + "\n" + " " * ind + "]"
    return go(obj, 0)


class Case:
    """One text. What is shared between versions is looked up in the parent directory, so successive
    revisions of one passage can share U and Q."""
    SHARED = ("U.json", "Q.json", "audience.json")          # never D or M: those belong to one text

    def __init__(self, path, corpus=None, annotator=None):
        self.path = Path(path)
        self.meta = self._get("case.json")
        self.id = self.meta["id"]
        self.units = self.meta["units"]
        self.audience = self.meta.get("audience") or (self._get("audience.json", {}) or {})
        self.D = self._get(f"D.{annotator}.json" if annotator else "D.json", None)
        self.D_name = f"D.{annotator}.json" if annotator else "D.json"
        self.D_sha = _digest(self.D) if self.D else None      # as read: locating signals edits D in memory
        self.U = self._get("U.json", None)
        self.M = self._get("M.json", None)
        self.Q = self._get("Q.json", None)
        self.acts = None                       # None: I.DISCLOSING
        self._resolve_text(corpus or os.environ.get("DENS_CORPUS"))
        self._index()

    def _index(self):
        self.has_text = all("text" in u for u in self.units)
        self.edus = [u for u in self.units if u.get("kind", "edu") == "edu"]
        self.index = {u["id"]: i for i, u in enumerate(self.units)}
        self.edu_no = {u["id"]: i + 1 for i, u in enumerate(self.edus)}

    def _get(self, name, default="required"):
        for base in (self.path, self.path.parent) if name in self.SHARED else (self.path,):
            if (base / name).exists():
                return read(base / name)
        if default == "required":
            held = sorted(p.parent.name for p in self.path.glob("*/case.json"))
            raise CaseError(f"{self.path}: no {name}" + (f". It holds several versions; name one: {', '.join(held)}" if held else ""))
        return default

    def _resolve_text(self, corpus):
        self.has_text = all("text" in u for u in self.units)
        if self.has_text or not corpus:
            return
        f = Path(corpus) / "annotations" / self.id / "units.json"
        if not f.exists():
            return
        text = {u["id"]: u["text"] for u in read(f)["units"]}
        for u in self.units:
            u["text"] = text[u["id"]]
            if u.get("sha256") and sha(u["text"]) != u["sha256"]:
                raise CaseError(f"{self.id}/{u['id']}: private text does not match its recorded hash")
        self.has_text = True

    def position(self, unit):
        """Seconds for timed media, otherwise the unit's ordinal."""
        u = self.units[self.index[unit]]
        return u.get("t", self.index[unit])

    def words(self):
        return sum(u.get("n", len(u.get("text", "").split())) for u in self.edus)
