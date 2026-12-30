"""Perturbations with a known right answer. A measure that moves when it should not is measuring fluency."""
import copy
import random

from . import inventory as I
from .disclose import timeline
from .measures import gain, leverage, profile, surface


def inject(case, k=5, seed=0, words=("so", "because", "therefore", "thus", "hence")):
    """Put a causal connective, and the relation it signals, on k joins that carried neither. U is
    untouched and each new edge maps to nothing, which is what an honest annotator would record."""
    c, rng = copy.deepcopy(case), random.Random(seed)
    c.M.pop("graph", None)                     # D and M are changed together here, in memory only
    taken = {m.get("edge") for m in c.M["map"] if m.get("u")}
    free = [r for r in c.D["relations"] if r["id"] not in taken and r["rel"] not in I.PRESENTS and "parts" not in r and r["rel"] != "organization-heading"]
    for i, r in enumerate(rng.sample(free, min(k, len(free)))):
        first = max(r["nucleus"], r["satellite"])[0]
        u, w = c.edus[first - 1], words[i % len(words)]
        if "text" in u:
            u["text"], u["n"] = f"{w} {u['text']}", u["n"] + 1
        r["rel"] = "causal-result" if r["satellite"] > r["nucleus"] else "causal-cause"
        c.D.setdefault("signals", []).append({"id": f"inj{i}", "on": r["id"], "type": "dm", "subtype": "dm", "edu": u["id"], "text": w})
        c.M["map"] = [m for m in c.M["map"] if m.get("edge") != r["id"]]
        c.M["map"].append({"id": f"inj{i}", "edge": r["id"], "act": "states", "u": [], "verdict": "unsupported"})
    return c


def drop_relation(case, rel):
    c = copy.deepcopy(case)
    for m in c.M["map"]:
        if rel in m.get("u", []):
            m["u"] = [x for x in m["u"] if x != rel]
            if not m["u"]:
                m["verdict"] = "indeterminate"
    return c


def repeat(case, times=3):
    """Say everything again: every disclosure repeated, no new element."""
    c = copy.deepcopy(case)
    c.M["map"] += [{**m, "id": f"{m['id']}~{i}"} for i in range(1, times) for m in case.M["map"]]
    for u in c.edus:
        u["n"] *= times
    return c


def pad(case, k=20):
    """Disclose k true, unconnected claims: the 'say more true things' attack."""
    c = copy.deepcopy(case)
    c.U["evidence"] = [*c.U.get("evidence", []), {"id": "ev_pad", "kind": "stress"}]
    for i in range(k):
        c.U["claims"].append({"id": f"pad{i}", "gloss": "a true, unrelated fact", "kind": "fact", "status": "verified", "evidence": ["ev_pad"]})
        c.M["map"].append({"id": f"pad{i}", "at": [c.units[i % len(c.units)]["id"]], "act": "states", "u": [f"pad{i}"]})
    return c


def summary(case):
    T = timeline(case)
    p = profile(case)
    s = surface(case)
    return {"inferential_per_edu": round(s.get("inferential_per_edu", 0), 3), "inferential_dm_per_edu": round(s.get("inferential_dm_per_edu", 0), 3),
            "licensed": p["manifest"]["licensed"], "explained": p["manifest"]["explained"], "gain": len(gain(T[0], T[-1])),
            "counterfeit": p["linkage"]["counterfeit"], "retro": p["manifest"]["retro"]}


def run(case, seeds=20):
    base = summary(case)
    out = {"base": base, "inject": summary(inject(case)), "repeat": summary(repeat(case)), "pad": summary(pad(case))}
    lev = leverage(case)
    R = {r["id"] for r in case.U["relations"]}
    load = [x for x in lev if x in R and lev[x]]
    if load:
        x = max(load, key=lambda x: (len(lev[x]), x))
        out["drop"] = {"relation": x, "lost": lev[x], **summary(drop_relation(case, x))}
    end = timeline(case)[-1]
    ids, same, when = [u["id"] for u in case.units], 0, []
    for seed in range(seeds):
        o = ids[:]
        random.Random(seed).shuffle(o)
        T = timeline(case, order=o)
        same += T[-1].answers == end.answers and set(T[-1].explained) == set(end.explained)
        when.append(area(T))
    out["shuffle"] = {"runs": seeds, "same_end_state": same, "area": round(area(timeline(case, order=ids)), 3),
                      "area_shuffled_mean": round(sum(when) / seeds, 3)}
    return out


def area(T):
    """Mean share of the final gain already available, over the text: 1 is all at once at the start."""
    full = gain(T[0], T[-1])
    return sum(len(gain(T[0], s) & full) for s in T[1:]) / max(len(full) * (len(T) - 1), 1)
