"""From U back to prose: choose what must be disclosed, order it, and check text written from the plan.

`plan` never writes sentences. It says which claims and relations a reader needs, in what order, and
which eRST relations could carry each step. The author writes the lines; `verify` then holds them to
the graph. That split keeps selection, order and wording with the author, and warrant with U.
"""
import re

from . import inventory as I
from .disclose import State, _evaluate, met, options
from .ground import closure, index
from .signals import detect, lexicon

HEDGE = re.compile(r"\b(may|might|could|can|suggests?|estimate[ds]?|model(s|led)?|likely|probably|perhaps|thought|"
                   r"believed?|appears?|seems?|if|when|unless|assum\w+|about|sometimes|hypothes\w+|usually)\b", re.I)


def connectives(types, floor=0.6):
    """DMs whose uses in GUM mostly mark a relation able to present one of these U types."""
    labels = {lab for lab, t in I.PRESENTS.items() if t & set(types)}
    out = []
    for w, e in lexicon().items():
        tot = sum(e["rel"].values())
        if tot >= 5 and sum(c for r, c in e["rel"].items() if r in labels) / tot >= floor:
            out.append((w, tot))
    return [w for w, _ in sorted(out, key=lambda x: -x[1])]


def need(U, audience, goals, threshold=I.WARRANTED):
    """A smallest-first derivation of the goals from what the audience has. A goal, and any claim whose
    kind is 'derived', must be derived rather than asserted."""
    C, R = index(U)
    lim = I.RANK[threshold]
    have = set(closure(U, audience.get("claims", []), audience.get("relations", []), threshold))
    arels = set(audience.get("relations", []))
    memo = {}

    def cost(c, goal=False, path=()):
        if c in have:
            return 0, frozenset()
        if (c, goal) in memo:
            return memo[c, goal]
        best = None
        if not goal and C[c].get("kind") != "derived" and I.RANK[C[c]["status"]] <= lim:
            best = (1, frozenset({c}))
        for r in R.values():
            if r["conclusion"] != c or I.RANK[r["status"]] > lim or c in path:
                continue
            parts = [cost(p, False, (*path, c)) for p in r["premises"]]
            if any(p is None for p in parts):
                continue
            els = frozenset().union(*(p[1] for p in parts)) | (frozenset() if r["id"] in arels else {r["id"]})
            k = len(els) + I.RANK[r["status"]] / 10
            if best is None or k < best[0]:
                best = (k, els)
        if not path:
            memo[c, goal] = best
        return best
    out, lost = set(), []
    for g in goals:
        if isinstance(g, list):         # any one will do: take the cheapest that can be derived
            tries = [need(U, audience, [x], threshold) for x in g]
            tries = [t for t, bad in tries if not bad]
            out |= min(tries, key=len) if tries else set()
            lost += [] if tries else g
            continue
        if g in R:
            parts = [cost(p) for p in R[g]["premises"]]
            b = None if None in parts or I.RANK[R[g]["status"]] > lim else (
                0, frozenset().union(*(p[1] for p in parts)) | (frozenset() if g in arels else {g}))
        else:
            b = cost(g, True)
        if b is None:
            lost.append(g)
        else:
            out |= b[1]
    for x in sorted(out):       # drop anything the union made redundant
        t = out - {x}
        rels = arels | {y for y in t if y in R}
        b = closure(U, set(audience.get("claims", [])) | {y for y in t if y in C}, rels, threshold)
        if all(met(g, R, b, rels, threshold) for g in goals if g not in lost):
            out = t
    return out, lost


def plan(U, audience, questions, policy="reveal", explain=(), threshold=I.WARRANTED):
    """An ordered list of moves. Policies:
      direct  premises, then the relation that uses them, for each goal in turn
      reveal  the observations to be explained, the question they raise, then the rest as in direct
    The goals themselves are left to the reader unless they were asked for as recall."""
    C, R = index(U)
    goals = [g for q in questions for g in q["goal"]]
    els, lost = need(U, audience, goals, threshold)
    goals = options(goals)
    front = [c for c in explain if c not in audience.get("claims", [])] if policy == "reveal" else []
    for c in explain:
        whys = [r for r in R.values() if r["conclusion"] == c and r["type"] in I.EXPLANATORY and I.RANK[r["status"]] <= I.RANK[threshold]]
        if whys and not any(r["id"] in els for r in whys):
            r = min(whys, key=lambda r: (I.RANK[r["status"]], len(r["premises"])))
            more, _ = need(U, audience, r["premises"], threshold)
            stated = {p for p in r["premises"] if C[p].get("kind") != "derived"}
            els |= {r["id"], c} | more | stated - set(audience.get("claims", []))
        els.add(c)
    done, moves = set(audience.get("claims", [])), []

    def say(c, act="state"):
        if c not in done:
            done.add(c)
            moves.append({"act": act, "u": [c], "gloss": C[c]["gloss"], "status": C[c]["status"]})
    for c in front:
        say(c, "observe")
    if front:
        moves.append({"act": "ask", "u": [], "gloss": "why " + " / ".join(C[c]["gloss"] for c in front),
                      "erst": ["topic-question", "topic-solutionhood"]})
    derived = {R[x]["conclusion"] for x in els if x in R}

    def connect(r):
        for p in r["premises"]:
            if p in done:
                continue
            for q in (R[x] for x in sorted(els) if x in R and R[x]["conclusion"] == p and x not in used):
                used.add(q["id"])
                connect(q)
            if p in els:
                say(p)
        moves.append({"act": "connect", "u": [r["id"]], "type": r["type"], "status": r["status"],
                      "gloss": r.get("gloss") or f"{' + '.join(r['premises'])} → {r['conclusion']}",
                      "conditions": r.get("conditions"),
                      "erst": sorted(lab for lab, t in I.PRESENTS.items() if r["type"] in t),
                      "dm": connectives([r["type"]])[:6]})
        done.add(r["conclusion"])
    used = set()
    for g in [*goals, *explain, *sorted(els)]:            # each goal in turn, premises before what uses them
        for r in [R[g]] if g in R else [R[x] for x in sorted(els) if x in R and R[x]["conclusion"] == g and g in derived]:
            if r["id"] in els and r["id"] not in used:
                used.add(r["id"])
                connect(r)
    for x in sorted(els):
        if x in C:
            say(x)
    for q in questions:
        moves.append({"act": "leave", "u": options(q["goal"]), "gloss": q["text"], "question": q["id"]})
    for i, m in enumerate(moves, 1):
        m["n"] = i
    return {"policy": policy, "elements": sorted(els), "underivable": lost, "moves": moves}


LINE = re.compile(r"^\s*(?:[-*]\s+)?\{([^}]*)\}\s?(.*)$")


def parse_prose(text):
    """Aligned prose: one EDU a line, each opening with the U elements it makes available.

        {c1} The sharks stay still for hours.
        {c4 R2} That lets the fish settle around them.
        {} Watch what happens next.

    A fenced block is an exhibit. Its tag, if any, goes on the opening fence: ```{c2}. Lines opening with
    "# " are notes to the author.
    """
    out, fence = [], None
    for i, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("```"):
            if fence is None:
                tag = re.search(r"\{([^}]*)\}", ln)
                fence = {"id": f"x{i}", "line": i, "u": tag[1].replace(",", " ").split() if tag else [], "text": "", "kind": "exhibit"}
            else:
                out.append(fence)
                fence = None
            continue
        if fence is not None:
            fence["text"] += ("\n" if fence["text"] else "") + ln
            continue
        m = LINE.match(ln)
        if m:
            out.append({"id": f"e{len(out) + 1}", "line": i, "u": m[1].replace(",", " ").split(), "text": m[2].strip(), "kind": "edu"})
        elif ln.strip() and not ln.lstrip().startswith(("# ", "<!--")):
            raise ValueError(f"line {i} has no {{…}} tag: {ln[:60]!r}")
    return out


def plain(text):
    """Aligned prose without its tags, as a reader would see it."""
    return "\n".join(f"```\n{u['text']}\n```" if u["kind"] == "exhibit" else u["text"] for u in parse_prose(text)) + "\n"


def verify(text, U, audience, questions=(), planned=None, threshold=I.WARRANTED):
    """Hold aligned prose to U. `errors` mean the text claims more than U supports or a needed link is
    missing; `warnings` are for the author to judge."""
    C, R = index(U)
    units = parse_prose(text)
    err, warn = [], []
    for u in units:
        for x in u["u"]:
            if x not in C and x not in R:
                err.append(f"line {u['line']}: U has no {x}")
            elif I.RANK[(C.get(x) or R[x])["status"]] > I.RANK[threshold]:
                err.append(f"line {u['line']}: {x} is {(C.get(x) or R[x])['status']} in U")
            elif (C.get(x) or R[x])["status"] in ("modelled", "conditional", "hypothesis") and u["kind"] == "edu" and not HEDGE.search(u["text"]):
                warn.append(f"line {u['line']}: {x} is only {(C.get(x) or R[x])['status']}, and the wording does not say so")
    if err and any("U has no" in e for e in err):
        return {"ok": False, "errors": err, "warnings": warn}
    for d in detect([u["text"] if u["kind"] == "edu" else "" for u in units]):
        tot = sum(d["families"].values())
        labels = {r for r, c in d["relations"].items() if c / tot >= 0.05}
        shown = set().union(*(I.PRESENTS.get(r, set()) for r in labels if r in I.INFERENTIAL)) if labels else set()
        share = sum(c for r, c in d["relations"].items() if r in I.INFERENTIAL) / tot
        if share < 0.5:
            continue
        u = units[d["edu"] - 1]
        near = {x for v in units[max(0, d["edu"] - 2):d["edu"] + 1] for x in v["u"] if x in R}
        types = {R[x]["type"] for x in u["u"] if x in R}
        if not types & shown:
            err.append(f"line {u['line']}: '{d['text']}' presents a dependency, but the line carries no relation of a fitting type"
                       + (f" (nearby: {', '.join(sorted(near))})" if near else ""))
    s = State("prior", -1, set(audience.get("claims", [])), set(audience.get("relations", [])), {})

    class Shim:                         # _evaluate reads only these
        pass
    shim = Shim()
    shim.U, shim.Q = U, {"questions": list(questions)}
    hist = [_evaluate(shim, s, threshold).answers]
    first, unmet = {}, []
    for i, u in enumerate(units):
        for x in u["u"]:
            if x in R:
                late = [p for p in R[x]["premises"] if p not in s.given and p not in u["u"] and p not in s.warranted]
                if late:
                    unmet.append((x, late, u["line"]))
                s.rels.add(x)
            else:
                s.given.add(x)
                first.setdefault(x, u["id"])
        s = State(u["id"], i, set(s.given), set(s.rels), dict(first))
        hist.append(_evaluate(shim, s, threshold).answers)
    for x, late, ln in unmet:
        (warn if all(p in s.warranted for p in late) else err).append(
            f"line {ln}: {x} is used before {', '.join(late)}" + ("" if all(p in s.warranted for p in late) else ", which never becomes available"))
    for q in questions:
        if s.answers[q["id"]] != "licensed":
            err.append(f"{q['id']} is {s.answers[q['id']]} at the end of the text")
    if planned:
        got = {x for u in units for x in u["u"]}
        err += [f"planned element {x} is not in the text" for x in planned["elements"] if x not in got]
        kind = {q["id"]: q.get("kind") for q in questions}
        warn += [f"{m['question']}: the plan leaves this to the reader, and the text answers it ({x})" for m in planned["moves"]
                 if m["act"] == "leave" and kind[m["question"]] in ("transfer", "limit") for x in m["u"] if x in C and x in got]
    return {"ok": not err, "errors": err, "warnings": warn, "answers": s.answers,
            "when": {q["id"]: next((units[i - 1]["id"] if i else "prior" for i, h in enumerate(hist) if h[q["id"]] == "licensed"), None) for q in questions},
            "explained": s.explained, "units": len(units), "words": sum(len(u["text"].split()) for u in units if u["kind"] == "edu")}
