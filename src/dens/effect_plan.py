"""Construct a witness-bearing account with the existing planner and prose tags."""

from . import construct, effects, ground
from .model import CaseError


def _prior(case):
    return {
        "unit": "prior",
        "pos": -1,
        "ids": [*case.audience.get("claims", []), *case.audience.get("relations", [])],
    }


def _require_goals(report, questions):
    missing = {q["id"] for q in questions} - set(report["trace"][-1]["answers"])
    if missing:
        raise CaseError(f"goals still open: {sorted(missing)}")


def arrange(case, questions, *, explain=(), observations=(), policy="reveal", binary=None, **options):
    """Use PR 1's selection and preferred order. Schedule the first ready move.

    Observations are supplied explicitly by the author, never inferred from
    missing endpoints. No prerequisites are borrowed from the future.
    """
    if policy not in {"direct", "reveal"}:
        raise CaseError("unknown disclosure policy")
    proposal = construct.plan(case.U, case.audience, questions, policy=policy, explain=explain)
    if proposal["underivable"]:
        raise CaseError(f"no pilot plan for {proposal['underivable']}")
    claims, rules = ground.index(case.U)
    if set(observations) - claims.keys():
        raise CaseError("observations must be claim ids")
    todo = [x for m in proposal["moves"] if m["act"] != "leave" for x in m["u"]]
    # Put an authored observation next to its first intended explanation.
    for x in observations:
        if x not in todo:
            at = next(
                (i for i, y in enumerate(todo) if y in rules and rules[y]["conclusion"] == x), len(todo)
            )
            todo.insert(at, x)
    frames = [_prior(case)]
    while todo:
        failures = {}
        for index, x in enumerate(todo):
            candidate = {"unit": f"m{len(frames)}", "pos": len(frames), "ids": [x]}
            row = effects.project(case, frames + [candidate], **options)["trace"][-1]
            if x in row["state"]["facts"] or x in row["state"]["used"]:
                frames.append(candidate)
                todo.pop(index)
                break
            failures[x] = row["blocked"][x]
        else:
            raise CaseError(f"no ready move: {failures}")
    report = effects.check(effects.project(case, frames, **options), binary)
    _require_goals(report, questions)
    return proposal, report


def verify_account(case, text, questions, proposal, *, binary=None, **options):
    """Check the tags twice. A relation must be usable on its own tagged line."""
    audit = construct.verify(text, case.U, case.audience, questions, planned=proposal)
    if not audit["ok"]:
        raise CaseError("; ".join(audit["errors"]))
    frames = [_prior(case)] + [
        {"unit": unit["id"], "pos": unit["line"], "ids": unit["u"]} for unit in construct.parse_prose(text)
    ]
    report = effects.check(effects.project(case, frames, **options), binary)
    for row in report["trace"]:
        for x in row["ids"]:
            if x in row["blocked"]:
                raise CaseError(f"{row['unit']}: {x} {row['blocked'][x]}")
    _require_goals(report, questions)
    return audit, report
