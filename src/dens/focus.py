"""Typed focus-and-retrieval accessibility semantics, eRST soft costs, and Lean differential checker.

Separates persistent grounded knowledge (`store`: facts, offers, used) from bounded
current focus (`focus`) and finite retrieval cost. Compares six accessibility models:

- `perfect-memory`   : zero retrieval cost (recovers `dens.effects` / `Dens.Kernel`)
- `lru-uniform`      : bounded LRU focus + uniform unit retrieval cost
- `lru-erst-soft`    : bounded LRU focus + eRST/SDRT right-frontier soft retrieval cost
- `lru-recency-decay`: bounded LRU focus + stepped recency-distance retrieval cost
- `erst-hard-gate`   : bounded LRU focus + hard right-frontier gate (comparator)
- `fifo-uniform`     : bounded FIFO focus without refresh-on-hit (non-monotone comparator)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from . import disclose, effects, erst, ground
from . import inventory as I
from .model import Case, CaseError

MODELS = (
    "perfect-memory",
    "lru-uniform",
    "lru-erst-soft",
    "lru-recency-decay",
    "erst-hard-gate",
    "fifo-uniform",
)


def promote_lru(cap: int, x: str, focus: list[str]) -> list[str]:
    """Bounded LRU move-to-front focus update (matches `Dens.promote`)."""
    rest = [y for y in focus if y != x]
    return ([x] + rest)[:cap]


def promote_fifo(cap: int, x: str, focus: list[str]) -> list[str]:
    """Bounded FIFO focus update without refresh-on-hit (matches `Dens.promoteFIFO`)."""
    if x in focus:
        return focus[:cap]
    return ([x] + focus)[:cap]


def req_facts(rule: dict) -> list[str]:
    """Deduplicated required facts for a rule use (matches `Dens.reqFacts`)."""
    raw = list(rule["premises"]) if rule["kind"] == "entails" else [rule["conclusion"], *rule["premises"]]
    seen: list[str] = []
    for p in raw:
        if p not in seen:
            seen.append(p)
    return seen


def retrieval_cost(cost_fn, focus: list[str], rule: dict) -> int:
    """Sum of retrieval costs for required facts not currently in focus."""
    focus_set = set(focus)
    return sum(0 if p in focus_set else cost_fn(p) for p in req_facts(rule))


# --- eRST / SDRT incremental right frontier ------------------------------------------------------


def _primary_nuclear_edus(D: dict, span: tuple[int, int], by_extent: dict) -> set[int]:
    """Nuclear head EDU(s) of a span in the eRST primary tree."""
    a, b = span
    if a == b:
        return {a}
    rel = by_extent.get(span)
    if rel is None:
        return {b}
    if "parts" in rel:
        # Multinuclear: rightmost nuclear part is the most recent head in discourse order.
        parts = erst.children(rel)
        return _primary_nuclear_edus(D, tuple(parts[-1]), by_extent)
    return _primary_nuclear_edus(D, tuple(rel["nucleus"]), by_extent)


def right_frontier_edus(D: dict | None, k: int) -> set[int]:
    """Incremental eRST/SDRT right-frontier EDUs at 1-based EDU ordinal `k`.

    Causal (never looks past EDU `k` for closed spans):
    1. EDU `k` itself is open.
    2. Walking up all primary tree relations containing `k`:
       - If `k` lies in a post-nuclear satellite (`nucleus < satellite`), the preceding
         nucleus's nuclear head EDU(s) remain open on the SDRT right frontier (subordination).
       - If `k` lies in a post-satellite nucleus (`satellite < nucleus`) and the relation
         directly attaches a preceding satellite (e.g. `context-background`), only the
         satellite's nuclear head EDU is accessible if `k` is the first EDU of the nucleus
         or if linked via the relation's direct spine; in strict SDRT, completed pre-nuclear
         satellites are closed once the nucleus progresses, EXCEPT nuclear heads directly
         subordinating/framing the current span. To distinguish right-frontier vs buried
         satellites cleanly, we keep:
           (a) preceding nucleus heads when `k` is in a post-nuclear satellite (standard RFC),
           (b) preceding immediate satellite heads ONLY if `k == nucleus[0]` (direct boundary),
           (c) multinuclear coordination closes earlier conjuncts (standard SDRT RFC).
    3. Any eRST secondary edge whose source or target contains `k` (or an open ancestor of `k`)
       and whose opposite endpoint lies entirely in `1..k-1` opens that endpoint's nuclear head(s).
    """
    if not D or k <= 0:
        return set()
    by_extent = {tuple(erst.extent(r)): r for r in D.get("relations", [])}
    frontier: set[int] = {k}
    open_spans: set[tuple[int, int]] = {(k, k)}

    # Collect all ancestors containing k in bottom-up span-size order.
    ancestors = sorted(
        (rel for rel in D.get("relations", []) if erst.extent(rel)[0] <= k <= erst.extent(rel)[1]),
        key=lambda r: erst.extent(r)[1] - erst.extent(r)[0],
    )
    for rel in ancestors:
        ext = tuple(erst.extent(rel))
        open_spans.add(ext)
        if "parts" in rel:
            # Coordination closes preceding conjuncts in SDRT; no earlier conjunct added.
            continue
        nuc = tuple(rel["nucleus"])
        sat = tuple(rel["satellite"])
        if sat[0] <= k <= sat[1] and nuc[1] < k:
            # Post-nuclear satellite: dominating nucleus remains on the right frontier.
            frontier |= _primary_nuclear_edus(D, nuc, by_extent)
        elif nuc[0] <= k <= nuc[1] and sat[1] < k and k == nuc[0]:
            # Immediate boundary after a pre-nuclear satellite (e.g. framing/background).
            frontier |= _primary_nuclear_edus(D, sat, by_extent)

    # eRST secondary edges explicitly open non-local targets that have already appeared.
    for edge in D.get("secondary", []):
        src = tuple(edge["source"])
        tgt = tuple(edge["target"])
        if src in open_spans and tgt[1] < k:
            frontier |= _primary_nuclear_edus(D, tgt, by_extent)
        elif tgt in open_spans and src[1] < k:
            frontier |= _primary_nuclear_edus(D, src, by_extent)

    return frontier


def unit_to_edu_ordinal(case: Case) -> dict[str, int]:
    """Map every unit id (EDUs and exhibits) to the latest 1-based EDU ordinal at/before it."""
    mapping: dict[str, int] = {"prior": 0}
    cur = 0
    for u in case.units:
        if u.get("kind", "edu") == "edu":
            cur += 1
        mapping[u["id"]] = cur
    return mapping


def _frame_costs_and_frontier(
    model: str,
    case: Case,
    frame_idx: int,
    unit_id: str,
    last_seen_frame: dict[str, int],
    last_seen_edu: dict[str, int],
    edu_ord: dict[str, int],
    c_rf: int = 1,
    c_off: int = 2,
    cost_D: dict | None = None,
) -> tuple[dict[str, int], int, list[str]]:
    """Compute per-claim retrieval costs, default cost, and right-frontier claim list for a frame."""
    if model == "perfect-memory":
        return {}, 0, sorted(last_seen_frame)
    if model in ("lru-uniform", "fifo-uniform"):
        return {}, 1, sorted(last_seen_frame)

    k = edu_ord.get(unit_id, 0)
    if model in ("lru-erst-soft", "erst-hard-gate"):
        rf_edus = right_frontier_edus(cost_D if cost_D is not None else case.D, k)
        frontier_claims = sorted(
            p for p, e in last_seen_edu.items() if e > 0 and e in rf_edus
        )
        costs = {
            p: (c_rf if (last_seen_edu.get(p, 0) in rf_edus and last_seen_edu.get(p, 0) > 0) else c_off)
            for p in last_seen_frame
        }
        return costs, c_off, frontier_claims

    if model == "lru-recency-decay":
        costs = {}
        for p, seen_at in last_seen_frame.items():
            if seen_at <= 0:  # from prior only
                costs[p] = 3
            else:
                dist = frame_idx - seen_at
                costs[p] = 1 if dist <= 6 else (2 if dist <= 15 else 3)
        return costs, 3, sorted(p for p, c in costs.items() if c <= 1)

    raise CaseError(f"unknown accessibility model: {model}")


def _lean_mode(model: str) -> str:
    if model == "fifo-uniform":
        return "fifo"
    if model == "erst-hard-gate":
        return "hard_gate"
    return "lru"


def _ready_kernel(r: dict, facts: set[str], offers: set[str], denied: dict[str, str]) -> bool:
    rid = r["cert"]["id"]
    if rid in denied or rid not in offers:
        return False
    if not set(r["premises"]) <= facts:
        return False
    return r["kind"] == "entails" or r["conclusion"] in facts


def project_focus(
    case: Case,
    frames: list[dict],
    *,
    model: str = "lru-erst-soft",
    cap: int = 4,
    retrieval_budget: int = 1,
    height_budget: int = 3,
    assume=(),
    withhold=(),
    c_rf: int = 1,
    c_off: int = 2,
    auto_fire_evicts: bool = True,
    cost_D: dict | None = None,
) -> dict:
    """Evaluate a sequence of disclosure/callback frames under a focus-and-retrieval model.

    Each frame discloses its `ids` as:
    - `give p` if claim `p` is not yet in `store.facts`,
    - `recall p` if claim `p` is ALREADY in `store.facts` (explicit repetition / callback),
    - `offer id` if `id` is a rule.

    Then evaluates candidate offered rules up to `height_budget` rounds under the
    frame's focus and retrieval-cost constraint. The rounds start again at each frame, with
    what earlier frames derived as givens. So `height_budget` limits work per frame, unlike the
    height of a whole argument in `dens.effects`, and a small one can give more here than there.

    When `auto_fire_evicts=True` (default, directly verified by Lean's `focus-replay`),
    each accepted `use r` updates `focus` via `promote(cap, r.conclusion, focus)` just as
    in `Dens.Focus.stepFocus`.
    When `auto_fire_evicts=False`, uses snapshot semantics (`WithinFocus`) for accessibility
    evaluation without mutating focus mid-frame (strictly monotone in `cap` even under
    automatic rule firing).
    """
    if model not in MODELS:
        raise CaseError(f"unknown accessibility model: {model}")
    if cap < 0 or retrieval_budget < 0 or height_budget < 0:
        raise CaseError("negative capacity or budget")

    u = effects.theory(case, assume=assume, withhold=withhold)
    facts_tbl = {f["id"]: f for f in u["facts"]}
    rules_tbl = {r["cert"]["id"]: r for r in u["rules"]}
    denied = {}
    for x, c in facts_tbl.items():
        if reason := effects._denial(c, u):
            denied[x] = reason
    for x, r in rules_tbl.items():
        if reason := effects._denial(r["cert"], u):
            denied[x] = reason
        elif missing := sorted(({r["conclusion"]} | set(r["premises"])) & denied.keys()):
            denied[x] = "unavailable certificate: " + ", ".join(missing)

    questions = (case.Q or {}).get("questions", [])
    edu_ord = unit_to_edu_ordinal(case)
    promoter = promote_fifo if model == "fifo-uniform" else promote_lru

    known: set[str] = set()
    offered: set[str] = set()
    used: set[str] = set()
    focus: list[str] = []
    last_seen_frame: dict[str, int] = {}
    last_seen_edu: dict[str, int] = {}
    trace = []

    for frame_idx, frame in enumerate(frames):
        unit_id = frame["unit"]
        cur_edu = edu_ord.get(unit_id, 0)
        actions: list[dict] = []
        ok: list[bool] = []
        callbacks: list[str] = []
        fresh_gives: list[str] = []
        blocked: dict[str, str] = {}

        for x in frame["ids"]:
            if x in facts_tbl:
                if x in known:
                    actions.append({"recall": {"p": x}})
                    ok.append(True)
                    callbacks.append(x)
                    focus = promoter(cap, x, focus)
                    last_seen_frame[x] = frame_idx
                    last_seen_edu[x] = cur_edu
                else:
                    actions.append({"give": {"p": x}})
                    if x not in denied:
                        ok.append(True)
                        known.add(x)
                        fresh_gives.append(x)
                        focus = promoter(cap, x, focus)
                        last_seen_frame[x] = frame_idx
                        last_seen_edu[x] = cur_edu
                    else:
                        ok.append(False)
                        blocked[x] = denied[x]
            elif x in rules_tbl:
                actions.append({"offer": {"id": x}})
                ok.append(True)
                offered.add(x)
            else:
                raise CaseError(f"unknown disclosure {x}")

        costs_map, default_cost, frontier_claims = _frame_costs_and_frontier(
            model,
            case,
            frame_idx,
            unit_id,
            last_seen_frame,
            last_seen_edu,
            edu_ord,
            c_rf=c_rf,
            c_off=c_off,
            cost_D=cost_D,
        )
        cost_fn = lambda p, cm=costs_map, dc=default_cost: cm.get(p, dc)
        frontier_set = set(frontier_claims)

        def can_access(r: dict, cur_focus: list[str]) -> tuple[bool, int]:
            rc = retrieval_cost(cost_fn, cur_focus, r)
            if model == "erst-hard-gate":
                ok_gate = all((p in cur_focus) or (p in frontier_set) for p in req_facts(r))
                return ok_gate, rc
            return rc <= retrieval_budget, rc

        gains: list[dict] = []
        rule_costs: dict[str, int] = {}
        snapshot_focus = list(focus)

        for layer_idx in range(1, height_budget + 1):
            candidates = sorted(
                x for x in (offered - used) if _ready_kernel(rules_tbl[x], known, offered, denied)
            )
            fired_any = False
            for x in candidates:
                r = rules_tbl[x]
                eval_focus = focus if auto_fire_evicts else snapshot_focus
                accessible, rc = can_access(r, eval_focus)
                rule_costs[x] = rc
                if accessible:
                    actions.append({"use": {"r": r}})
                    ok.append(True)
                    gains.append(
                        {
                            "id": x,
                            "known": r["conclusion"] in known,
                            "retrieval_cost": rc,
                            "layer": layer_idx,
                        }
                    )
                    used.add(x)
                    known.add(r["conclusion"])
                    if auto_fire_evicts:
                        focus = promoter(cap, r["conclusion"], focus)
                    last_seen_frame[r["conclusion"]] = frame_idx
                    last_seen_edu[r["conclusion"]] = cur_edu
                    fired_any = True
            if not fired_any:
                break

        # Record rejected probes for remaining offered-but-unused rules.
        for x in sorted(offered - used):
            r = rules_tbl[x]
            if x in denied:
                blocked[x] = denied[x]
            else:
                missing = set(req_facts(r)) - known
                if missing:
                    blocked[x] = "needs " + ", ".join(sorted(missing))
                else:
                    eval_focus = focus if auto_fire_evicts else snapshot_focus
                    accessible, rc = can_access(r, eval_focus)
                    rule_costs[x] = rc
                    if accessible:
                        # The rounds ran out first. The checker would accept this step, so it isn't a rejected probe.
                        blocked[x] = f"height budget {height_budget}"
                        continue
                    if model == "erst-hard-gate":
                        off = sorted(p for p in req_facts(r) if p not in eval_focus and p not in frontier_set)
                        blocked[x] = "hard-gate off-frontier: " + ", ".join(off)
                    else:
                        blocked[x] = f"retrieval cost {rc} > budget {retrieval_budget}"
            actions.append({"use": {"r": r}})
            ok.append(False)

        state = {
            "ok": ok,
            "facts": sorted(known),
            "offers": sorted(offered),
            "used": sorted(used),
            "focus": list(focus),
        }
        trace.append(
            dict(
                **frame,
                actions=actions,
                costs=[{"claim": k, "cost": v} for k, v in sorted(costs_map.items())],
                defaultCost=default_cost,
                frontier=frontier_claims,
                state=state,
                fresh_gives=fresh_gives,
                callbacks=callbacks,
                gains=gains,
                rule_costs=rule_costs,
                blocked=blocked,
                answers=[q["id"] for q in questions if effects._met(q, known | used)],
            )
        )

    return {
        "case": case.id,
        "model": model,
        "lean_mode": _lean_mode(model),
        "cap": cap,
        "retrieval_budget": retrieval_budget,
        "height_budget": height_budget,
        "auto_fire_evicts": auto_fire_evicts,
        "theory": u,
        "trace": trace,
    }


def evaluate_focus(
    case: Case,
    *,
    strict: bool = False,
    model: str = "lru-erst-soft",
    cap: int = 4,
    retrieval_budget: int = 1,
    height_budget: int = 3,
    assume=(),
    withhold=(),
    c_rf: int = 1,
    c_off: int = 2,
    auto_fire_evicts: bool = True,
    cost_D: dict | None = None,
) -> dict:
    """Compile a `Case` to frames and evaluate under the chosen accessibility model."""
    effects.validate(case)
    acts = I.STRICT if strict else I.DISCLOSING
    entries: dict[str, list[dict]] = {}
    for m in case.M["map"]:
        if m["act"] in acts:
            entries.setdefault(disclose.anchor(case, m), []).append(m)
    frames = []
    # Preserve audience claim order (discourse order from lead-in) for deterministic focus state!
    aud_claims = list(case.audience.get("claims", []))
    aud_rels = list(case.audience.get("relations", []))
    for s in disclose.timeline(case, acts=acts):
        ms = entries.get(s.unit, [])
        if s.unit == "prior":
            ids = aud_claims + aud_rels
        else:
            ids = [x for m in ms for x in m.get("u", [])]
        frames.append({"unit": s.unit, "pos": s.pos, "ids": ids})
    report = project_focus(
        case,
        frames,
        model=model,
        cap=cap,
        retrieval_budget=retrieval_budget,
        height_budget=height_budget,
        assume=assume,
        withhold=withhold,
        c_rf=c_rf,
        c_off=c_off,
        auto_fire_evicts=auto_fire_evicts,
        cost_D=cost_D,
    )
    report["strict"] = strict
    return report


def replay_focus(report: dict, binary=None) -> list[dict]:
    """Send a focus report to Lean's `focus-replay` checker and return its verified frames."""
    path = binary or os.environ.get("DENS_FOCUS_REPLAY", "formal/.lake/build/bin/focus-replay")
    if not Path(path).is_file():
        raise CaseError("build the checker with (cd formal && lake build) or set DENS_FOCUS_REPLAY")
    payload = {
        "theory": report["theory"],
        "mode": report["lean_mode"],
        "cap": report["cap"],
        "budget": report["retrieval_budget"],
        "frames": [
            {
                "actions": row["actions"],
                "costs": row["costs"],
                "defaultCost": row["defaultCost"],
                "frontier": row["frontier"],
            }
            for row in report["trace"]
        ],
    }
    result = subprocess.run(
        [str(Path(path).resolve())],
        input=json.dumps(payload, ensure_ascii=False) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def check_focus(report: dict, binary=None) -> dict:
    """Differentially verify every frame's booleans, persistent store, and focus against Lean."""
    if not report.get("auto_fire_evicts", True):
        raise CaseError("Lean focus-replay verifies step-by-step traces (auto_fire_evicts=True)")
    actual = replay_focus(report, binary)
    for row, got in zip(report["trace"], actual, strict=True):
        for k in ("facts", "offers", "used"):
            got[k].sort()
        if got != row["state"]:
            raise CaseError(f"Lean focus-replay disagrees at {row['unit']}: {got} vs {row['state']}")
    return report


def arguments(parser):
    parser.add_argument("case")
    parser.add_argument("--model", choices=MODELS, default="lru-erst-soft")
    parser.add_argument("--cap", type=int, default=4)
    parser.add_argument("--retrieval-budget", type=int, default=1)
    parser.add_argument("--height-budget", type=int, default=3)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--assume", action="append", default=[])
    parser.add_argument("--withhold", action="append", default=[])
    parser.add_argument("--no-lean", action="store_true", help="skip Lean focus-replay check")
    parser.set_defaults(fn=command)


def command(args):
    assume = "all" if args.assume == ["all"] else args.assume
    report = evaluate_focus(
        Case(args.case),
        strict=args.strict,
        model=args.model,
        cap=args.cap,
        retrieval_budget=args.retrieval_budget,
        height_budget=args.height_budget,
        assume=assume,
        withhold=args.withhold,
    )
    if not args.no_lean:
        check_focus(report)
    print(json.dumps(report, indent=2))
