import copy
import os
from pathlib import Path

import pytest

from dens.model import Case

ROOT = Path(__file__).parents[1]
CASES = sorted(p.parent for p in (ROOT / "cases").rglob("case.json"))
CORPUS = os.environ.get("DENS_CORPUS")

EV = [{"id": "ev", "kind": "run", "source": "toy"}]


def claim(i, status="verified", kind="fact"):
    return {"id": i, "gloss": i, "kind": kind, "status": status, "evidence": ["ev"]}


def rel(i, t, premises, conclusion, status="verified", **more):
    return {"id": i, "type": t, "premises": premises.split(), "conclusion": conclusion, "status": status, "evidence": ["ev"], **more}


class Toy(Case):
    """Sea ice: freezing leaves salt behind, salty water sinks. Four EDUs, one false link available."""

    def __init__(self):
        self.path, self.id, self.meta, self.acts = None, "toy", {}, None
        texts = ["The sea freezes.", "Ice holds no salt,", "so the water below is saltier.", "It sinks."]
        self.units = [{"id": f"e{i}", "kind": "edu", "n": len(t.split()), "text": t} for i, t in enumerate(texts, 1)]
        self.audience = {"claims": ["dense_sinks"], "relations": []}
        self.U = {"claims": [claim("freeze"), claim("no_salt"), claim("salty"), claim("dense_sinks"), claim("sinks", kind="derived"),
                             claim("warm", "contradicted")],
                  "relations": [rel("R1", "causes", "freeze no_salt", "salty"), rel("R2", "causes", "salty dense_sinks", "sinks"),
                                rel("X", "causes", "freeze", "warm", "contradicted")],
                  "rivals": [{"id": "wind", "gloss": "wind drives it down", "excluded_by": [["sinks"]]}], "evidence": copy.deepcopy(EV)}
        self.D = {"relations": [{"id": "r1", "rel": "causal-cause", "nucleus": [3, 3], "satellite": [2, 2]},
                                {"id": "r2", "rel": "joint-sequence", "parts": [[1, 1], [2, 3], [4, 4]]}],
                  "secondary": [], "signals": [{"id": "g1", "on": "r1", "type": "dm", "subtype": "dm", "edu": "e3", "text": "so"}]}
        self.M = {"map": [{"id": "m1", "at": ["e1"], "act": "states", "u": ["freeze"]}, {"id": "m2", "at": ["e2"], "act": "states", "u": ["no_salt"]},
                          {"id": "m3", "edge": "r1", "act": "states", "u": ["R1"]}, {"id": "m4", "at": ["e4"], "act": "states", "u": ["sinks"]},
                          {"id": "m5", "at": ["e3", "e4"], "act": "implies", "u": ["R2"]}]}
        self.Q = {"questions": [{"id": "why_sink", "text": "?", "kind": "why", "goal": ["R2"]}, {"id": "why_salty", "text": "?", "kind": "why", "goal": ["R1"]},
                                {"id": "is_warm", "text": "?", "kind": "what", "goal": ["salty"], "wrong": ["warm"]}]}
        self._index()


@pytest.fixture
def toy():
    return Toy()
