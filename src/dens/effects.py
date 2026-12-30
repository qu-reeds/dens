"""Compile dens disclosures to proposed Lean judgments. No text is sent to Lean.

The Python side chooses an interpretation and searches for witnesses. The Lean
side replays every action (including rejected probes) from the empty context.
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

from . import disclose, erst, ground
from . import inventory as I
from .model import Case, CaseError


def validate(case):
    if not all((case.U, case.D, case.M)):
        raise CaseError("effects requires D, U and M")
    bad = ground.validate(case.U) + erst.check(case.D, len(case.edus)) + disclose.validate(case)
    claims, rules = ground.index(case.U)
    for key, table in (("claims", claims), ("relations", rules)):
        bad.extend(f"wrong audience {key}: {x}" for x in case.audience.get(key, []) if x not in table)
    for e in case.U.get("evidence", []):
        for key in ("id", "source", "anchor"):
            if not e.get(key, "").strip():
                bad.append(f"evidence {e.get('id')} lacks {key}")
    for rows in (case.units, case.M["map"], (case.Q or {}).get("questions", [])):
        if len({x["id"] for x in rows}) != len(rows):
            bad.append("duplicate unit, map or question id")
    for m in case.M["map"]:
        if m["act"] != "omits" and "edge" not in m and not m.get("at"):
            bad.append(f"empty anchor {m['id']}")
    times = [x["t"] for x in case.units if "t" in x]
    if times != sorted(times):
        bad.append("out-of-order timestamps")
    if bad:
        raise CaseError("; ".join(bad))


def _scoped(c):
    # Even supported records can carry conditions (e.g. Wend c_all).
    return c["status"] in {"conditional", "modelled"} or bool(c.get("conditions"))


def theory(case, *, assume=(), withhold=()):
    """Assumptions name qualified U records. No conditional scope is implicit."""
    validate(case)
    claims, rules = ground.index(case.U)
    sources = {e["id"] for e in case.U.get("evidence", [])}
    scoped = {x for x, c in (claims | rules).items() if _scoped(c)}
    keys = scoped if assume == "all" else set(assume)
    if keys - scoped or set(withhold) - sources:
        raise CaseError("unknown scope or evidence key")

    def cert(c):
        x = c["id"]
        return {
            "id": x,
            "status": c["status"],
            "evidence": c.get("evidence", []),
            "scope": [x] if x in scoped else [],
        }

    return {
        "facts": [cert(c) for c in claims.values()],
        "rules": [
            {"cert": cert(r), "kind": r["type"], "premises": r["premises"], "conclusion": r["conclusion"]}
            for r in rules.values()
        ],
        "sources": sorted(sources - set(withhold)),
        "assumptions": sorted(keys),
    }


def _denial(c, u):
    if c["status"] not in {"verified", "supported", "modelled", "conditional"}:
        return c["status"]
    if not c["evidence"] or set(c["evidence"]) - set(u["sources"]):
        return "missing evidence"
    if set(c["scope"]) - set(u["assumptions"]):
        return "missing assumption"
    return None


def _requirements(r):
    # Support, history, mechanism etc. cannot produce a new fact by themselves.
    return set(r["premises"]) | ({r["conclusion"]} if r["kind"] != "entails" else set())


def _search(given, offered, rules, denied, budget):
    """Minimum height of an argument from the whole prefix. Givens cost 0.
    Search by layers, keeping all accessible last steps even on known claims.
    """
    depths = dict.fromkeys(given, 0)
    witnesses = {}
    pending = set(offered) - denied.keys()
    for height in range(1, budget + 1):
        ready = sorted(x for x in pending if _requirements(rules[x]) <= depths.keys())
        if not ready:
            break
        for x in ready:
            witnesses[x] = height
            depths.setdefault(rules[x]["conclusion"], height)
            pending.remove(x)
    return depths, witnesses


def _met(question, available):
    return all(
        any(x in available for x in group) if isinstance(group, list) else group in available
        for group in question["goal"]
    )


def project(case, frames, *, budget=3, assume=(), withhold=()):
    """frames contain a unit, position and U ids to disclose together.
    Pending offers can mature later. They never license an earlier use.
    """
    if budget < 0:
        raise CaseError("negative reasoning budget")
    u = theory(case, assume=assume, withhold=withhold)
    facts = {f["id"]: f for f in u["facts"]}
    rules = {r["cert"]["id"]: r for r in u["rules"]}
    denied = {}
    for x, c in facts.items():
        if reason := _denial(c, u):
            denied[x] = reason
    for x, r in rules.items():
        if reason := _denial(r["cert"], u):
            denied[x] = reason
        elif missing := sorted(({r["conclusion"]} | set(r["premises"])) & denied.keys()):
            denied[x] = "unavailable certificate: " + ", ".join(missing)

    questions = (case.Q or {}).get("questions", [])
    given, offered, used, known = set(), set(), set(), set()
    trace = []
    for frame in frames:
        previous = known.copy()
        actions, ok, blocked = [], [], {}
        for x in frame["ids"]:
            if x in facts:
                actions.append({"give": {"p": x}})
                ok.append(x not in denied)
                if x not in denied:
                    given.add(x)
                    known.add(x)
                else:
                    blocked[x] = denied[x]
            elif x in rules:
                actions.append({"offer": {"id": x}})
                ok.append(True)
                offered.add(x)
            else:
                raise CaseError(f"unknown disclosure {x}")
        depths, witnesses = _search(given, offered, rules, denied, budget)
        gains = []
        for x in witnesses:
            if x in used:
                continue
            r = rules[x]
            actions.append({"use": {"r": r}})
            ok.append(True)
            gains.append(
                {
                    "id": x,
                    "known": r["conclusion"] in known,
                    "earlier": r["conclusion"] in previous,
                    "depth": witnesses[x],
                }
            )
            used.add(x)
            known.add(r["conclusion"])
        for x in sorted(offered - used):
            missing = _requirements(rules[x]) - known
            if x in denied or missing:
                blocked[x] = denied.get(x, "needs " + ", ".join(sorted(missing)))
                actions.append({"use": {"r": rules[x]}})
                ok.append(False)
            else:
                blocked[x] = "budget"  # kernel readiness and search depth are distinct
        state = {"ok": ok, "facts": sorted(known), "offers": sorted(offered), "used": sorted(used)}
        trace.append(
            dict(
                **frame,
                actions=actions,
                state=state,
                blocked=blocked,
                gains=gains,
                depths=depths,
                witnesses=witnesses,
                answers=[q["id"] for q in questions if _met(q, known | used)],
            )
        )
    # Keep qualifications and evidence addresses beside the machine payload.
    # Public case files already contain any necessary redactions.
    scope = {
        c["id"]: c.get("conditions") or c.get("note") or c["gloss"]
        for c in case.U["claims"] + case.U["relations"]
        if _scoped(c)
    }
    return {
        "case": case.id,
        "source": case.meta.get("source"),
        "budget": budget,
        "scope": scope,
        "evidence": case.U.get("evidence", []),
        "theory": u,
        "trace": trace,
    }


def evaluate(case, *, strict=False, **kwargs):
    validate(case)
    acts = I.STRICT if strict else I.DISCLOSING
    entries = {}
    for m in case.M["map"]:
        if m["act"] in acts:
            entries.setdefault(disclose.anchor(case, m), []).append(m)
    frames = []
    for s in disclose.timeline(case, acts=acts):
        ms = entries.get(s.unit, [])
        ids = sorted(s.given | s.rels) if s.unit == "prior" else [x for m in ms for x in m.get("u", [])]
        frames.append(
            {
                "unit": s.unit,
                "pos": s.pos,
                "ids": ids,
                "pilot": s.answers,
                "pilot_live": s.live,
                "mapping": [
                    {k: m[k] for k in ("id", "act", "edge", "at", "u", "hedged") if k in m} for m in ms
                ],
            }
        )
    report = project(case, frames, **kwargs)
    # Audit is a separate view of presented links, never a rule of inference.
    report.update(
        strict=strict, audit=[{k: v for k, v in row.items() if k != "note"} for row in disclose.audit(case)]
    )
    return report


def replay(theory, frames, binary=None, *, budget=None):
    path = binary or os.environ.get("DENS_REPLAY", "formal/.lake/build/bin/replay")
    if not Path(path).is_file():
        raise CaseError("build the checker with (cd formal && lake build) or set DENS_REPLAY")
    request = json.dumps({"theory": theory, "frames": frames, "budget": budget}, ensure_ascii=False)
    result = subprocess.run(
        [str(Path(path).resolve())], input=request + "\n", capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def check(report, binary=None):
    trace = report["trace"]
    actual = replay(report["theory"], [row["actions"] for row in trace], binary, budget=report["budget"])
    for row, got in zip(trace, actual, strict=True):
        for k in ("facts", "offers", "used"):
            got[k].sort()
        for key, collection in (("depths", "facts"), ("witnesses", "used")):
            if sorted(got[key]) != got[collection] or got.pop(key) != row[key]:
                raise CaseError(f"Lean disagrees on {key} at {row['unit']}")
        if got != row["state"]:
            raise CaseError(f"Lean disagrees at {row['unit']}: {got} vs {row['state']}")
    return report


def focus(report, claim, unit=None):
    """Expand incoming and outgoing witnesses, with shortest premise proofs.

    The slice contains direct links only. Proof height strictly decreases
    down derived premises. No composition of causal or evidential arrows.
    """
    trace = report["trace"]
    row = trace[-1] if unit is None else next((t for t in trace if t["unit"] == unit), None)
    facts = {f["id"]: f for f in report["theory"]["facts"]}
    rules = {r["cert"]["id"]: r for r in report["theory"]["rules"]}
    if row is None or claim not in facts:
        raise CaseError("unknown focus claim or unit")
    depths, witnesses = row["depths"], row["witnesses"]
    cited = set()
    scopes = {}

    def record(c):
        cited.update(c["evidence"])
        scopes.update({k: report["scope"][k] for k in c["scope"]})
        return c

    def first(x, field):
        return next(t["unit"] for t in trace if x in t[field])

    def proof(p):
        d = depths[p]
        result = {"claim": record(facts[p]), "height": d, "available": first(p, "depths")}
        if d == 0:
            result["given"] = first(p, "ids")
        else:
            result["via"] = [
                link(x)
                for x, n in witnesses.items()
                if n == d and rules[x]["kind"] == "entails" and rules[x]["conclusion"] == p
            ]
        return result

    def link(x):
        r = rules[x]
        return {
            "rule": record(r["cert"]),
            "kind": r["kind"],
            "conclusion": record(facts[r["conclusion"]]),
            "offered": first(x, "ids"),
            "accessible": first(x, "witnesses"),
            "height": witnesses[x],
            "premises": [proof(p) for p in r["premises"]],
        }

    related = [x for x in witnesses if claim in rules[x]["premises"] or claim == rules[x]["conclusion"]]
    explaining = [x for x in related if rules[x]["kind"] in I.EXPLANATORY]
    return {
        "case": report["case"],
        "unit": row["unit"],
        "claim": claim,
        "accepted": proof(claim) if claim in depths else None,
        "reasons": [link(x) for x in explaining if rules[x]["conclusion"] == claim],
        "consequences": [link(x) for x in explaining if claim in rules[x]["premises"]],
        "other": [link(x) for x in related if x not in explaining],
        "blocked": {
            x: reason
            for x, reason in row["blocked"].items()
            if x == claim
            or (x in rules and (claim == rules[x]["conclusion"] or claim in rules[x]["premises"]))
        },
        "scope": scopes,
        "evidence": [e for e in report["evidence"] if e["id"] in cited],
    }


def arguments(parser):
    parser.add_argument("case")
    parser.add_argument("--focus", help="show witnesses for a claim id")
    parser.add_argument("--at", help="focus at this unit (default: last)")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--budget", type=int, default=3)
    parser.add_argument("--assume", action="append", default=[], help="qualified U id, or all")
    parser.add_argument("--withhold", action="append", default=[], help="evidence id")
    parser.set_defaults(fn=command)


def command(args):
    if args.at and not args.focus:
        raise CaseError("--at requires --focus")
    assume = "all" if args.assume == ["all"] else args.assume
    report = evaluate(
        Case(args.case), strict=args.strict, budget=args.budget, assume=assume, withhold=args.withhold
    )
    check(report)
    print(json.dumps(focus(report, args.focus, args.at) if args.focus else report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    try:
        command(parser.parse_args())
    except CaseError as exc:
        parser.error(str(exc))
