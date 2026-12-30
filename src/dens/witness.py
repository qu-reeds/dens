"""Witness-dependent typed derivation engine and Lean `wreplay` bridge.

Extends `dens.effects` without altering PR #3's semantics. Rules may carry
`witnessPremises` (list of monotone `WReq` dicts: `hasRule`, `explains`,
`explainsFrom`, `explainsAvoid`). The Python layer search matches Lean's
mutually inductive `wLayer` / `WWithinFact` / `WWithinWit` judgments, and
`check_witness` differentially verifies every frame against `wreplay`.
"""

import json
import os
import subprocess
from pathlib import Path

from . import effects
from .model import CaseError

EXPLANATORY_KINDS = {
    "entails",
    "causes",
    "mechanism",
    "history",
    "constrains",
    "enables",
    "motivates",
}


def matches_wreq(req, rule):
    """Exact mirror of `Dens.Witness.WReq.matchesRule`."""
    if "hasRule" in req:
        return rule["cert"]["id"] == req["hasRule"]["id"]
    if "explains" in req:
        return rule["kind"] in EXPLANATORY_KINDS and rule["conclusion"] == req["explains"]["claim"]
    if "explainsFrom" in req:
        d = req["explainsFrom"]
        return (
            rule["kind"] in EXPLANATORY_KINDS
            and rule["conclusion"] == d["claim"]
            and d["premise"] in rule["premises"]
        )
    if "explainsAvoid" in req:
        d = req["explainsAvoid"]
        return (
            rule["kind"] in EXPLANATORY_KINDS
            and rule["conclusion"] == d["claim"]
            and d["avoid"] not in rule["premises"]
        )
    raise CaseError(f"unknown WReq: {req}")


def sat_wreq(used_rules, req):
    return any(matches_wreq(req, w) for w in used_rules)


def make_wreq(tag, **kwargs):
    """Construct a Lean-JSON-compatible WReq dict."""
    if tag == "hasRule":
        return {"hasRule": {"id": kwargs["id"]}}
    if tag == "explains":
        return {"explains": {"claim": kwargs["claim"]}}
    if tag == "explainsFrom":
        return {"explainsFrom": {"claim": kwargs["claim"], "premise": kwargs["premise"]}}
    if tag == "explainsAvoid":
        return {"explainsAvoid": {"claim": kwargs["claim"], "avoid": kwargs["avoid"]}}
    raise CaseError(f"unknown WReq tag: {tag}")


def lift_theory(base_theory, extra_facts=(), extra_rules=(), extra_sources=(), extra_assumptions=()):
    """Lift a PR #3 theory dict into a `WTheory` dict, optionally adding witness-dependent rules."""
    facts = list(base_theory["facts"])
    seen_facts = {f["id"] for f in facts}
    for f in extra_facts:
        if f["id"] not in seen_facts:
            facts.append(f)
            seen_facts.add(f["id"])
    rules = [
        {**r, "witnessPremises": list(r.get("witnessPremises", []))}
        for r in base_theory["rules"]
    ]
    seen_rules = {r["cert"]["id"] for r in rules}
    for r in extra_rules:
        rid = r["cert"]["id"]
        if rid not in seen_rules:
            rules.append({**r, "witnessPremises": list(r.get("witnessPremises", []))})
            seen_rules.add(rid)
    return {
        "facts": facts,
        "rules": rules,
        "sources": sorted(set(base_theory["sources"]) | set(extra_sources)),
        "assumptions": sorted(set(base_theory["assumptions"]) | set(extra_assumptions)),
    }


def _wsearch(given, offered, rules, denied, budget):
    """Mutually inductive height-bounded search mirroring `Dens.Witness.wLayer`.

    At height 0: facts = given, used = {}.
    At height h+1: every admitted offered rule whose fact premises are in layer h
    facts, whose witness premises are satisfied by layer h witnesses, and (if non-entails)
    whose conclusion is in layer h facts enters layer h+1 witnesses (and its conclusion
    enters layer h+1 facts).
    """
    depths = dict.fromkeys(given, 0)
    witnesses = {}
    used_rules = []
    pending = set(offered) - denied.keys()
    for height in range(1, budget + 1):
        prev_facts = set(depths.keys())
        prev_used = list(used_rules)
        ready = []
        for x in sorted(pending):
            r = rules[x]
            req_facts = set(r["premises"]) | ({r["conclusion"]} if r["kind"] != "entails" else set())
            if req_facts <= prev_facts and all(sat_wreq(prev_used, req) for req in r.get("witnessPremises", [])):
                ready.append(x)
        if not ready:
            break
        for x in ready:
            witnesses[x] = height
            depths.setdefault(rules[x]["conclusion"], height)
            used_rules.append(rules[x])
            pending.remove(x)
    return depths, witnesses


def _denial_w(u):
    facts = {f["id"]: f for f in u["facts"]}
    rules = {r["cert"]["id"]: r for r in u["rules"]}
    denied = {}
    for x, c in facts.items():
        if reason := effects._denial(c, u):
            denied[x] = reason
    for x, r in rules.items():
        if reason := effects._denial(r["cert"], u):
            denied[x] = reason
        elif not r["premises"] and not r.get("witnessPremises"):
            denied[x] = "no premises"
        elif missing := sorted(({r["conclusion"]} | set(r["premises"])) & denied.keys()):
            denied[x] = "unavailable certificate: " + ", ".join(missing)
    return facts, rules, denied


def project_witness(wtheory, frames, *, budget=4, questions=()):
    """Project disclosure frames through the witness-dependent kernel."""
    if budget < 0:
        raise CaseError("negative reasoning budget")
    facts, rules, denied = _denial_w(wtheory)
    given, offered, used_ids, known = set(), set(), set(), set()
    used_objs = []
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
        depths, witnesses = _wsearch(given, offered, rules, denied, budget)
        gains = []
        # Emit newly ready witnesses in ascending height order so witness premises fire first.
        for x, h in sorted(witnesses.items(), key=lambda kv: (kv[1], kv[0])):
            if x in used_ids:
                continue
            r = rules[x]
            actions.append({"use": {"r": r}})
            ok.append(True)
            gains.append(
                {
                    "id": x,
                    "known": r["conclusion"] in known,
                    "earlier": r["conclusion"] in previous,
                    "depth": h,
                    "witness_dependent": bool(r.get("witnessPremises")),
                }
            )
            used_ids.add(x)
            used_objs.append(r)
            known.add(r["conclusion"])
        for x in sorted(offered - used_ids):
            r = rules[x]
            req_facts = set(r["premises"]) | ({r["conclusion"]} if r["kind"] != "entails" else set())
            missing_facts = req_facts - known
            missing_wreqs = [req for req in r.get("witnessPremises", []) if not sat_wreq(used_objs, req)]
            if x in denied or missing_facts or missing_wreqs:
                if x in denied:
                    blocked[x] = denied[x]
                else:
                    parts = []
                    if missing_facts:
                        parts.append("facts " + ", ".join(sorted(missing_facts)))
                    if missing_wreqs:
                        parts.append("witnesses " + ", ".join(json.dumps(req, sort_keys=True) for req in missing_wreqs))
                    blocked[x] = "needs " + "; ".join(parts)
                actions.append({"use": {"r": r}})
                ok.append(False)
            else:
                blocked[x] = "budget"
        state = {"ok": ok, "facts": sorted(known), "offers": sorted(offered), "used": sorted(used_ids)}
        trace.append(
            dict(
                **frame,
                actions=actions,
                state=state,
                blocked=blocked,
                gains=gains,
                depths=depths,
                witnesses=witnesses,
                answers=[q["id"] for q in questions if effects._met(q, known | used_ids)],
            )
        )
    return {"budget": budget, "theory": wtheory, "trace": trace}


def wreplay(wtheory, frames, binary=None, *, budget=None):
    """Run the compiled Lean `wreplay` binary on a witness-dependent request."""
    path = binary or os.environ.get("DENS_WREPLAY", "formal/.lake/build/bin/wreplay")
    if not Path(path).is_file():
        raise CaseError("build the witness checker with (cd formal && lake build) or set DENS_WREPLAY")
    request = json.dumps({"theory": wtheory, "frames": frames, "budget": budget}, ensure_ascii=False)
    result = subprocess.run(
        [str(Path(path).resolve())], input=request + "\n", capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def check_witness(report, binary=None):
    """Differentially verify a projected witness report against Lean `wreplay`."""
    trace = report["trace"]
    actual = wreplay(
        report["theory"], [row["actions"] for row in trace], binary, budget=report["budget"]
    )
    for row, got in zip(trace, actual, strict=True):
        for k in ("facts", "offers", "used"):
            got[k].sort()
        for key, collection in (("depths", "facts"), ("witnesses", "used")):
            if sorted(got[key]) != got[collection] or got.pop(key) != row[key]:
                raise CaseError(f"Lean wreplay disagrees on {key} at {row['unit']}")
        if got != row["state"]:
            raise CaseError(f"Lean wreplay disagrees at {row['unit']}: {got} vs {row['state']}")
    return report


def capability_diff(wtheory, base_facts, base_offers, candidate_rule_id, *, budget=4):
    """Compare future derivable facts/witnesses when `candidate_rule_id` is added as a witness
    vs when only its premises and conclusion are accepted as bare facts (fixed-fact capability
    enrichment test).

    Continuation probes offer `base_offers` plus all witness-dependent rules in `wtheory`
    (rules with non-empty `witnessPremises`), without silently offering unrelated fact-only rules.
    """
    _, rules, denied = _denial_w(wtheory)
    r = rules[candidate_rule_id]
    witness_dep_rules = {rid for rid, rule in rules.items() if rule.get("witnessPremises")}
    probe_offers = sorted((set(base_offers) | witness_dep_rules) - {candidate_rule_id})
    enriched_offers = sorted(set(probe_offers) | {candidate_rule_id})
    req_facts = set(r["premises"]) | ({r["conclusion"]} if r["kind"] != "entails" else set())
    enriched_given = sorted(set(base_facts) | {r["conclusion"]} | req_facts)
    f0_same_prems, w0_same_prems = _wsearch(enriched_given, probe_offers, rules, denied, budget)
    f1, w1 = _wsearch(enriched_given, enriched_offers, rules, denied, budget)
    return {
        "rule": candidate_rule_id,
        "conclusion": r["conclusion"],
        "fixed_fact_target": r["conclusion"] in base_facts,
        "missing_premises": sorted(req_facts - set(base_facts)),
        "unlocked_facts": sorted(set(f1) - set(f0_same_prems)),
        "unlocked_witnesses": sorted(set(w1) - set(w0_same_prems) - {candidate_rule_id}),
        "baseline_facts": sorted(f0_same_prems),
        "enriched_facts": sorted(f1),
    }


def observe_state(wtheory, facts, used_ids, observer="why"):
    """Compute observation-relative projection of a state for redundancy checking."""
    rules = {r["cert"]["id"]: r for r in wtheory["rules"]}
    used = [rules[x] for x in used_ids if x in rules]
    if observer == "facts":
        return {"facts": sorted(set(facts))}
    if observer == "why":
        return {
            "explained": sorted({r["conclusion"] for r in used if r["kind"] in EXPLANATORY_KINDS})
        }
    if observer == "premise_basis":
        return {
            "bases": sorted(
                {
                    (r["conclusion"], r["kind"], tuple(sorted(r["premises"])))
                    for r in used
                    if r["kind"] in EXPLANATORY_KINDS
                }
            )
        }
    if observer == "exact":
        return {"used": sorted(set(used_ids))}
    raise CaseError(f"unknown observer: {observer}")
