"""The series pass: validate, compare and summarise coarse sequence inventories of whole episodes."""
from collections import Counter
from pathlib import Path

from .agree import kappa
from .ingest import srt
from .redact import corpus_grams, words

LEVELS = {"molecular", "physiology", "behaviour", "population", "ecosystem", "physical", "evolutionary", "human"}
TINBERGEN = {"mechanism", "development", "adaptive", "evolution", "none"}
VERBS = {"causes", "enables", "requires", "evolved-for", "prevents"}
REVEAL = {"retrospective", "prospective", "simultaneous", "none"}


def sec(t):
    m, s = t.split(":")
    return int(m) * 60 + int(s)


def mmss(x):
    return f"{int(x) // 60:02}:{int(x) % 60:02}"


def condensed(path):
    """Cue start times and text, one cue a line: the form an annotator reads."""
    return "\n".join(f"{mmss(a)} {t}" for a, _, t in srt(path)[0]) + "\n"


def check(S, srt_path, corpus=None):
    cues = {mmss(a) for a, _, _ in srt(srt_path)[0]}
    bad, last = [], -1
    for q in S["sequences"]:
        i = q["id"]
        for k in ("start", "end", "puzzle", "mechanism"):
            if q.get(k) is not None and q[k] not in cues:
                bad.append(f"{i}: {k} {q[k]} is not the start time of a cue")
        if sec(q["start"]) < last:
            bad.append(f"{i}: starts before the sequence above it")
        last = sec(q["start"])
        for k in ("puzzle", "mechanism"):
            if q.get(k) and not sec(q["start"]) <= sec(q[k]) <= sec(q["end"]):
                bad.append(f"{i}: {k} lies outside the sequence")
        bad += [f"{i}: unknown level {x}" for x in q["levels"] if x not in LEVELS]
        bad += [f"{i}: unknown question {x}" for x in q["tinbergen"] if x not in TINBERGEN]
        bad += [f"{i}: bad link {l}" for l in q["chain"] if len(l) != 3 or l[1] not in VERBS]
        if q["reveal"] not in REVEAL:
            bad.append(f"{i}: unknown reveal {q['reveal']}")
        s, n = q["strength"], len(q["chain"])
        if (s >= 3 and n < 2) or (s >= 1 and n < 1) or (s == 0 and n):
            bad.append(f"{i}: strength {s} does not fit {n} links")
        if s == 4 and len(q["levels"]) < 3:
            bad.append(f"{i}: strength 4 needs three levels")
        if q["mechanism"] is None and s > 1:
            bad.append(f"{i}: strength {s} but no mechanism time")
        if q["reveal"] == "retrospective" and (not q["puzzle"] or not q["mechanism"] or sec(q["puzzle"]) > sec(q["mechanism"])):
            bad.append(f"{i}: a retrospective reveal needs a puzzle time before its mechanism time")
    if corpus:
        bank = corpus_grams(corpus)
        for q in S["sequences"]:
            for t in [q["subject"], q["note"], str(q.get("rivals", "")), *(x for l in q["chain"] for x in l)]:
                w = words(t)
                bad += [f"{q['id']}: copies the source: {' '.join(w[k:k + 6])!r}" for k in range(len(w) - 5) if tuple(w[k:k + 6]) in bank]
    return bad


def align(A, B, floor=0.5):
    """Pair sequences by overlap in time (intersection over the shorter)."""
    out, used = [], set()
    for a in A["sequences"]:
        best = max(((min(sec(a["end"]), sec(b["end"])) - max(sec(a["start"]), sec(b["start"]))) / max(min(sec(a["end"]) - sec(a["start"]), sec(b["end"]) - sec(b["start"])), 1), j)
                   for j, b in enumerate(B["sequences"]))
        if best[0] >= floor and best[1] not in used:
            used.add(best[1])
            out.append((a, B["sequences"][best[1]]))
    return out


def compare(A, B):
    P = align(A, B)
    lev = [(x in a["levels"], x in b["levels"]) for a, b in P for x in sorted(LEVELS)]
    return {"sequences": [len(A["sequences"]), len(B["sequences"])], "paired": len(P),
            "strength_exact": sum(a["strength"] == b["strength"] for a, b in P),
            "strength_within_1": sum(abs(a["strength"] - b["strength"]) <= 1 for a, b in P),
            "strength_kappa": kappa([a["strength"] for a, _ in P], [b["strength"] for _, b in P]),
            "chained_kappa": kappa([a["strength"] >= 3 for a, _ in P], [b["strength"] >= 3 for _, b in P]),
            "reveal_kappa": kappa([a["reveal"] for a, _ in P], [b["reveal"] for _, b in P]),
            "level_kappa": kappa([x for x, _ in lev], [y for _, y in lev]),
            "mechanism_within_30s": sum(bool(a["mechanism"]) and bool(b["mechanism"]) and abs(sec(a["mechanism"]) - sec(b["mechanism"])) <= 30 for a, b in P),
            "both_have_mechanism": sum(bool(a["mechanism"]) and bool(b["mechanism"]) for a, b in P)}


def summary(S):
    q = S["sequences"]
    lag = sorted(sec(x["mechanism"]) - sec(x["puzzle"]) for x in q if x["reveal"] == "retrospective")
    return {"episode": S["episode"], "sequences": len(q), "strength": dict(sorted(Counter(x["strength"] for x in q).items())),
            "reveal": dict(Counter(x["reveal"] for x in q)), "tinbergen": dict(Counter(t for x in q for t in x["tinbergen"])),
            "levels": dict(Counter(l for x in q for l in x["levels"])), "links": sum(len(x["chain"]) for x in q),
            "hedged": sum(bool(x["hedged"]) for x in q if x["strength"] >= 2), "explained": sum(x["strength"] >= 2 for x in q),
            "median_lag_s": lag[len(lag) // 2] if lag else None}
