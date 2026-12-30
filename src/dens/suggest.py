"""Question-independent explanatory suggestion prototype.

STRICT BLINDNESS GUARANTEE:
Nothing in this module accepts, loads, or inspects `case.Q` or any reserved questions.
All explanatory opportunities are discovered purely from:
  1. `U` (claims, relations, statuses, conditions, rivals, evidence),
  2. the audience prior and current draft state (or an existing evaluated prefix),
  3. optional witness-dependent rules (`WTheory`), and
  4. optional finite ground-truth witness tables / naming-key schemas for automatic
     functional-dependency (FD) and minimal-separating-key counterexample mining.
"""

from itertools import combinations, product

from . import disclose, effects, ground
from . import witness as W
from .model import CaseError


def discover_fd_counterexamples(rows, *, attributes=None, targets=None):
    """Discover verified functional dependencies, layout/attribute invariances, and
    minimal counterexample pairs for failing single-attribute FDs `X -> Y`.

    Purely data-driven over any finite relational table `rows : list[dict]`.
    Never sees any question set.
    """
    if not rows:
        return {"invariances": [], "verified_fds": [], "counterexamples": [], "cardinality": {}}
    cols = list(attributes) if attributes is not None else sorted({k for r in rows for k in r})
    tgt_cols = list(targets) if targets is not None else list(cols)

    cardinality = {c: len({r[c] for r in rows if c in r}) for c in cols}
    verified_fds = []
    counterexamples = []
    for x in cols:
        for y in tgt_cols:
            if x == y:
                continue
            by_x = {}
            pairs = []
            for r in rows:
                vx, vy = r[x], r[y]
                if vx in by_x and by_x[vx][y] != vy:
                    pairs.append((by_x[vx], r))
                else:
                    by_x.setdefault(vx, r)
            if not pairs:
                verified_fds.append({"lhs": [x], "rhs": y})
            else:
                # Deduplicate witness pairs by (lhs value, rhs pair) and sort deterministically.
                seen = set()
                dedup = []
                for a, b in pairs:
                    sig = (a[x], tuple(sorted((repr(a[y]), repr(b[y])))))
                    if sig not in seen:
                        seen.add(sig)
                        dedup.append({"left": a, "right": b, "shared": {x: a[x]}, "differs": {y: [a[y], b[y]]}})
                counterexamples.append(
                    {
                        "lhs": [x],
                        "rhs": y,
                        "counterexample_count": len(dedup),
                        "examples": dedup[:3],
                        "summary": (
                            f"`{x}` does not functionally determine `{y}`: "
                            f"e.g. {dedup[0]['shared']} maps to `{y}` = {dedup[0]['differs'][y][0]!r} "
                            f"vs {dedup[0]['differs'][y][1]!r}."
                        ),
                    }
                )

    # Detect exact invariance: an attribute `vary` whose change leaves `rhs` identical
    # for every fixed value of a key anchor `anchor` (e.g. `row`), deduplicating varied
    # attributes that induce the same partition (e.g. `layout` vs `bytes_per_entry`).
    invariances = []
    # Prefer anchors with highest cardinality (entity/row identifiers).
    max_card = max(cardinality.values()) if cardinality else 0
    key_anchors = [c for c in cols if cardinality[c] == max_card and max_card >= 2]
    # Keep only the primary (first alphabetically, or "row" if present) key anchor to avoid
    # duplicate reports across bijective columns (e.g. `row` and `dest`).
    if "row" in key_anchors:
        key_anchors = ["row"]
    else:
        key_anchors = key_anchors[:1]

    seen_partitions = set()
    # Sort varied candidates so non-numeric/categorical factors come before derived numeric widths.
    varied_candidates = sorted(
        (c for c in cols if cardinality[c] >= 2 and c not in key_anchors),
        key=lambda c: (isinstance(rows[0].get(c), (int, float)), c),
    )
    for anchor in key_anchors:
        grouped = {}
        for r in rows:
            grouped.setdefault(r[anchor], []).append(r)
        for vary in varied_candidates:
            if not any(len({r[vary] for r in grp}) > 1 for grp in grouped.values()):
                continue
            # Partition signature across rows: deduplicate 1-to-1 co-varying columns (e.g. layout / bytes_per_entry).
            vals = [r[vary] for r in rows]
            mapping = {}
            part = tuple(mapping.setdefault(v, len(mapping)) for v in vals)
            if part in seen_partitions:
                continue
            seen_partitions.add(part)
            invariant_targets = []
            sensitive_targets = []
            for y in tgt_cols:
                if y in (vary, anchor):
                    continue
                if all(len({r[y] for r in grp}) == 1 for grp in grouped.values()):
                    invariant_targets.append(y)
                else:
                    sensitive_targets.append(y)
            if invariant_targets:
                invariances.append(
                    {
                        "anchor": anchor,
                        "varied": vary,
                        "invariant": invariant_targets,
                        "sensitive": sensitive_targets,
                        "summary": (
                            f"Holding `{anchor}` fixed, varying `{vary}` leaves "
                            f"{', '.join(invariant_targets)} completely unchanged"
                            + (f" (affecting only {', '.join(sensitive_targets)})" if sensitive_targets else "")
                            + "."
                        ),
                    }
                )
    return {
        "cardinality": cardinality,
        "verified_fds": verified_fds,
        "counterexamples": counterexamples,
        "invariances": invariances,
    }


def banana_witness_rows(witness_json):
    """Build the flat ground-truth table (row, word, dest, steps, layout, bytes_per_entry)
    from `cases/mibz2-post9/witness.json` for question-independent FD mining.
    """
    facts = witness_json["facts"]
    bpe = facts["bytes_per_entry"]
    rows = []
    for layout, width in (("packed", bpe["packed"]), ("split", bpe["two u32 arrays"])):
        for row, word, dest, steps in facts["entries"]:
            rows.append(
                {
                    "row": row,
                    "word": word,
                    "dest": dest,
                    "steps": steps,
                    "layout": layout,
                    "bytes_per_entry": width,
                }
            )
    return rows


def discover_key_counterexamples(
    param_domains,
    distinguish_params,
    *,
    shared_prefix_params=(),
):
    """Discover minimal separating keys and concrete colliding counterexamples for every
    non-separating parameter subset (including strict subsets of the minimal key).

    Given:
      - `param_domains`: dict mapping each parameter name to a small finite test domain
        (at least 2 values for parameters that may differ).
      - `distinguish_params`: tuple/list of parameters that must differ between two distinct
        inputs (e.g. `("file_year", "file_month")` for Wend's `Differ("file_year", "file_month")`).
      - `shared_prefix_params`: parameters already fixed in the output prefix/directory
        (e.g. `("year", "month")` in Wend's `trips/year={year}/month={month}/<name>`),
        which are unconstrained between two runs and may therefore agree.

    Never sees any question set.
    """
    all_params = list(param_domains.keys())
    distinguish = tuple(distinguish_params)
    prefix = tuple(shared_prefix_params)

    # Enumerate all single-run parameter valuations.
    assignments = [
        dict(zip(all_params, vals, strict=True))
        for vals in product(*(param_domains[p] for p in all_params))
    ]
    # Pairs of runs that are distinct on `distinguish` AND share `prefix` (so prefix alone doesn't separate).
    distinct_pairs = []
    for i, a in enumerate(assignments):
        for b in assignments[i + 1 :]:
            if any(a[p] != b[p] for p in distinguish) and all(a[p] == b[p] for p in prefix):
                distinct_pairs.append((a, b))

    def first_collision(subset):
        for a, b in distinct_pairs:
            if all(a[p] == b[p] for p in subset):
                return {"run_a": a, "run_b": b, "shared_key": {p: a[p] for p in subset}}
        return None

    separating = []
    failing = []
    for size in range(len(all_params) + 1):
        for subset in combinations(all_params, size):
            col = first_collision(subset)
            if col is None:
                separating.append(subset)
            else:
                failing.append({"key": list(subset), "collision": col})

    # Minimal separating keys (inclusion-minimal).
    minimal_keys = [
        list(s)
        for s in separating
        if not any(set(other) < set(s) for other in separating)
    ]

    # Highlight strict subsets of minimal separating keys + pure prefix/non-source keys.
    strict_partial_keys = []
    for item in failing:
        kset = set(item["key"])
        is_strict_sub = any(kset < set(mk) for mk in minimal_keys)
        is_pure_prefix = bool(kset) and kset <= set(prefix)
        if is_strict_sub or is_pure_prefix:
            role = (
                "strict subset of minimal separating key"
                if is_strict_sub and kset
                else ("empty key (fixed name)" if not kset else "non-identifying / prefix-only key")
            )
            col = item["collision"]
            strict_partial_keys.append(
                {
                    "key": item["key"],
                    "role": role,
                    "collision": col,
                    "summary": (
                        f"Key `{item['key'] or ['(fixed)']}` ({role}) STILL collides: "
                        f"{ {p: col['run_a'][p] for p in distinguish} } vs "
                        f"{ {p: col['run_b'][p] for p in distinguish} } "
                        f"share {col['shared_key']}."
                    ),
                }
            )

    return {
        "distinguish_params": list(distinguish),
        "shared_prefix_params": list(prefix),
        "minimal_separating_keys": minimal_keys,
        "failing_boundaries": strict_partial_keys,
    }


def _default_wtheory_for_case(U, *, assume=(), withhold=(), extra_facts=(), extra_rules=()):
    """Build a WTheory directly from U (never touching case.Q)."""
    claims, rules = ground.index(U)
    sources = {e["id"] for e in U.get("evidence", [])}
    scoped = {x for x, c in (claims | rules).items() if effects._scoped(c)}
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

    base = {
        "facts": [cert(c) for c in claims.values()],
        "rules": [
            {"cert": cert(r), "kind": r["type"], "premises": r["premises"], "conclusion": r["conclusion"]}
            for r in rules.values()
        ],
        "sources": sorted(sources - set(withhold)),
        "assumptions": sorted(keys),
    }
    return W.lift_theory(base, extra_facts=extra_facts, extra_rules=extra_rules)


def suggest_opportunities(
    U,
    audience,
    *,
    current_facts=None,
    current_offers=None,
    current_used=None,
    blocked=None,
    assume=(),
    withhold=(),
    extra_facts=(),
    extra_rules=(),
    fd_table=None,
    fd_targets=None,
    key_schema=None,
    observer="why",
    budget=4,
):
    """Discover and rank explanatory opportunities WITHOUT seeing any questions.

    Returns a structured dict containing:
      - `opportunities`: ranked list of typed explanatory moves (`repair_contradicted`,
        `fixed_fact_capability`, `fixed_fact_explanation`, `exclude_rival`,
        `explanatory_bridge`, `unexcluded_rival_caveat`, `fd_counterexample`,
        `key_boundary_counterexample`).
      - `observer_redundancy`: which candidate explanatory rules are redundant under
        `observer` vs distinct under `premise_basis`.
      - `fd_analysis`: results of `discover_fd_counterexamples` (if `fd_table` given).
      - `key_analysis`: results of `discover_key_counterexamples` (if `key_schema` given).
    """
    claims, rules_u = ground.index(U)
    wt = _default_wtheory_for_case(
        U, assume=assume, withhold=withhold, extra_facts=extra_facts, extra_rules=extra_rules
    )
    _, wrules, denied = W._denial_w(wt)

    facts = set(audience.get("claims", [])) if current_facts is None else set(current_facts)
    offers = set(audience.get("relations", [])) if current_offers is None else set(current_offers)
    used = set() if current_used is None else set(current_used)
    blocked = dict(blocked or {})

    # Keep only admitted facts in active state.
    facts = {f for f in facts if f not in denied}
    used = {r for r in used if r in wrules and r not in denied}
    base_obs_coarse = W.observe_state(wt, facts, used, observer=observer)
    base_obs_basis = W.observe_state(wt, facts, used, observer="premise_basis")

    opportunities = []
    observer_redundancy = []

    # 1. Contradicted / blocked link repairs.
    for x, reason in sorted(blocked.items()):
        if x in wrules and reason in {"contradicted", "unsupported", "hypothesis"}:
            target = wrules[x]["conclusion"]
            repairs = [
                rid
                for rid, r in wrules.items()
                if rid not in denied
                and rid not in used
                and r["conclusion"] == target
                and r["kind"] in W.EXPLANATORY_KINDS
            ]
            for rid in sorted(repairs):
                r = wrules[rid]
                missing = sorted(set(r["premises"]) - facts)
                avoided = sorted(set(wrules[x]["premises"]) - set(r["premises"]))
                cap = W.capability_diff(wt, facts, offers | {rid}, rid, budget=budget)
                opportunities.append(
                    {
                        "kind": "repair_contradicted",
                        "priority": 100 + 10 * len(cap["unlocked_facts"]) - len(missing),
                        "replaces": x,
                        "rule": rid,
                        "conclusion": target,
                        "missing_premises": missing,
                        "avoids_premises": avoided,
                        "unlocked_facts": cap["unlocked_facts"],
                        "gloss": (rules_u[rid].get("gloss") if rid in rules_u else rid),
                        "rationale": (
                            f"Replace blocked `{x}` ({reason}) with admissible witness `{rid}` "
                            f"for `{target}` (premises: {r['premises']}; avoids {avoided})."
                        ),
                    }
                )

    # 2. Witness-capability enrichment & unexplained accepted facts.
    # Also compute hubness (how many admissible explanatory rules share a premise).
    out_degree = {}
    for rid, r in wrules.items():
        if rid not in denied and r["kind"] in W.EXPLANATORY_KINDS:
            for p in r["premises"]:
                out_degree[p] = out_degree.get(p, 0) + 1

    for rid in sorted(wrules):
        if rid in denied or rid in used:
            continue
        r = wrules[rid]
        if r["kind"] not in W.EXPLANATORY_KINDS:
            continue
        req_facts = set(r["premises"]) | ({r["conclusion"]} if r["kind"] != "entails" else set())
        missing = sorted(req_facts - facts)
        cap = W.capability_diff(wt, facts, offers, rid, budget=budget)
        after_coarse = W.observe_state(wt, facts | {r["conclusion"]}, used | {rid}, observer=observer)
        after_basis = W.observe_state(wt, facts | {r["conclusion"]}, used | {rid}, observer="premise_basis")
        coarse_redundant = after_coarse == base_obs_coarse
        basis_novel = after_basis != base_obs_basis
        if coarse_redundant:
            observer_redundancy.append(
                {
                    "rule": rid,
                    "conclusion": r["conclusion"],
                    "observer": observer,
                    "redundant_under_observer": True,
                    "distinct_premise_basis": basis_novel,
                    "unlocked_facts": cap["unlocked_facts"],
                }
            )
        is_fixed_fact = r["conclusion"] in facts
        unlocked = cap["unlocked_facts"]
        unlocked_w = cap["unlocked_witnesses"]
        hub_bonus = sum(1 for p in r["premises"] if out_degree.get(p, 0) >= 2)
        if is_fixed_fact and (unlocked or unlocked_w):
            opportunities.append(
                {
                    "kind": "fixed_fact_capability",
                    "priority": 90 + 10 * len(unlocked) + 5 * len(unlocked_w) - 2 * len(missing),
                    "rule": rid,
                    "conclusion": r["conclusion"],
                    "missing_premises": missing,
                    "unlocked_facts": unlocked,
                    "unlocked_witnesses": unlocked_w,
                    "coarse_redundant": coarse_redundant,
                    "gloss": (rules_u[rid].get("gloss") if rid in rules_u else rid),
                    "rationale": (
                        f"`{r['conclusion']}` is already accepted, but adding witness `{rid}` "
                        f"enriches capability at fixed facts (unlocks facts {unlocked}, witnesses {unlocked_w})."
                    ),
                }
            )
        elif is_fixed_fact and not coarse_redundant:
            opportunities.append(
                {
                    "kind": "fixed_fact_explanation",
                    "priority": 75 + 2 * hub_bonus - 3 * len(missing),
                    "rule": rid,
                    "conclusion": r["conclusion"],
                    "missing_premises": missing,
                    "unlocked_facts": unlocked,
                    "unlocked_witnesses": unlocked_w,
                    "coarse_redundant": False,
                    "gloss": (rules_u[rid].get("gloss") if rid in rules_u else rid),
                    "rationale": (
                        f"`{r['conclusion']}` is accepted without an explanatory witness; "
                        f"`{rid}` supplies its reason once {missing or 'no extra premises'} are shown."
                    ),
                }
            )
        elif unlocked or unlocked_w or len(missing) <= 2:
            opportunities.append(
                {
                    "kind": "explanatory_bridge",
                    "priority": 55 + 10 * len(unlocked) + 4 * len(unlocked_w) + 2 * hub_bonus - 5 * len(missing),
                    "rule": rid,
                    "conclusion": r["conclusion"],
                    "missing_premises": missing,
                    "unlocked_facts": unlocked,
                    "unlocked_witnesses": unlocked_w,
                    "coarse_redundant": coarse_redundant,
                    "gloss": (rules_u[rid].get("gloss") if rid in rules_u else rid),
                    "rationale": (
                        f"Connecting {r['premises']} via `{rid}` ({r['kind']}) establishes/explains "
                        f"`{r['conclusion']}`"
                        + (f" and unlocks {unlocked}" if unlocked else "")
                        + "."
                    ),
                }
            )

    # 3. Unresolved rivals (excludable vs genuinely open caveats).
    for rival in U.get("rivals", []):
        clauses = rival.get("excluded_by", [])
        if any(set(clause) <= facts for clause in clauses):
            continue
        if clauses:
            best = min(clauses, key=lambda cl: len(set(cl) - facts))
            need_facts = sorted(set(best) - facts)
            supporting_rules = sorted(
                rid
                for rid, r in wrules.items()
                if rid not in denied and r["conclusion"] in need_facts
            )
            opportunities.append(
                {
                    "kind": "exclude_rival",
                    "priority": 82 - 3 * len(need_facts),
                    "rival": rival["id"],
                    "rival_gloss": rival["gloss"],
                    "needed_facts": need_facts,
                    "supporting_rules": supporting_rules,
                    "rationale": (
                        f"Rival `{rival['id']}` ({rival['gloss']!r}) remains live; "
                        f"disclosing/deriving {need_facts} (via {supporting_rules}) rules it out."
                    ),
                }
            )
        else:
            opportunities.append(
                {
                    "kind": "unexcluded_rival_caveat",
                    "priority": 40,
                    "rival": rival["id"],
                    "rival_gloss": rival["gloss"],
                    "rationale": (
                        f"Rival `{rival['id']}` ({rival['gloss']!r}) has no excluding evidence in U; "
                        f"avoid overclaiming uniqueness and note this live alternative."
                    ),
                }
            )

    # 4. Data-driven FD counterexamples & invariances (question-independent).
    fd_analysis = None
    if fd_table is not None:
        fd_analysis = discover_fd_counterexamples(fd_table, targets=fd_targets)
        for inv in fd_analysis["invariances"]:
            opportunities.append(
                {
                    "kind": "invariance_opportunity",
                    "priority": 86,
                    "invariance": inv,
                    "rationale": inv["summary"],
                }
            )
        for cx in fd_analysis["counterexamples"]:
            # Prioritize counterexamples on meaningful non-trivial mappings (e.g. word -> dest, not layout -> row).
            lhs = cx["lhs"][0]
            rhs = cx["rhs"]
            if fd_analysis["cardinality"].get(lhs, 0) >= 3 and fd_analysis["cardinality"].get(rhs, 0) >= 3:
                opportunities.append(
                    {
                        "kind": "fd_counterexample",
                        "priority": 84,
                        "lhs": cx["lhs"],
                        "rhs": rhs,
                        "examples": cx["examples"],
                        "rationale": cx["summary"],
                    }
                )

    # 5. Minimal separating-key & partial-key boundary counterexamples (question-independent).
    key_analysis = None
    if key_schema is not None:
        key_analysis = discover_key_counterexamples(
            key_schema["param_domains"],
            key_schema["distinguish_params"],
            shared_prefix_params=key_schema.get("shared_prefix_params", ()),
        )
        opportunities.append(
            {
                "kind": "key_boundary_counterexample",
                "priority": 88,
                "minimal_separating_keys": key_analysis["minimal_separating_keys"],
                "failing_boundaries": key_analysis["failing_boundaries"],
                "rationale": (
                    f"Minimal separating key is {key_analysis['minimal_separating_keys']}; "
                    f"show why strict partial keys and non-identifying fields still collide "
                    f"({len(key_analysis['failing_boundaries'])} boundary counterexamples found)."
                ),
            }
        )

    opportunities.sort(key=lambda o: (-o["priority"], o["kind"], str(o.get("rule", o.get("rival", "")))))
    return {
        "question_blind": True,
        "observer": observer,
        "initial_facts": sorted(facts),
        "initial_used": sorted(used),
        "opportunities": opportunities,
        "observer_redundancy": observer_redundancy,
        "fd_analysis": fd_analysis,
        "key_analysis": key_analysis,
    }


def format_writer_brief(suggestions, *, max_items=7):
    """Format question-independent suggestions as a compact, neutral writer brief.

    Contains ZERO question text, ZERO question IDs, and ZERO answer keys.
    """
    lines = ["Explanatory opportunities discovered from ground truth (question-blind):"]
    for i, opp in enumerate(suggestions["opportunities"][:max_items], 1):
        lines.append(f"{i}. [{opp['kind']}] {opp['rationale']}")
        if opp["kind"] == "key_boundary_counterexample":
            for b in opp["failing_boundaries"]:
                if b["key"]:
                    lines.append(f"   - Boundary: {b['summary']}")
        elif opp["kind"] == "fd_counterexample":
            ex = opp["examples"][0]
            lines.append(f"   - Concrete witness: {ex['left']} vs {ex['right']}")
    return "\n".join(lines)


def arguments(parser):
    parser.add_argument("case", help="case directory (only U, audience, and optional draft state are read; Q is never read)")
    parser.add_argument("--from-draft", action="store_true", help="start from the case's evaluated draft state instead of prior audience")
    parser.add_argument("--at", help="unit in the draft trace (requires --from-draft)")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--assume", action="append", default=[], help="qualified U id, or all")
    parser.add_argument("--withhold", action="append", default=[], help="evidence id")
    parser.add_argument("--observer", choices=["facts", "why", "premise_basis", "exact"], default="why")
    parser.add_argument("--budget", type=int, default=4)
    parser.add_argument("--brief", action="store_true", help="print compact writer brief instead of JSON")
    parser.set_defaults(fn=command)


def command(args):
    import json
    from .model import Case

    if args.at and not args.from_draft:
        raise CaseError("--at requires --from-draft")
    case = Case(args.case)
    disclose._require_binding(case)
    # Explicitly drop Q so nothing downstream can ever touch reserved questions.
    case.Q = None
    assume = "all" if args.assume == ["all"] else args.assume
    current_facts = current_offers = current_used = blocked = None
    if args.from_draft:
        report = effects.evaluate(case, strict=args.strict, budget=args.budget, assume=assume, withhold=args.withhold)
        row = report["trace"][-1] if args.at is None else next(
            (t for t in report["trace"] if t["unit"] == args.at), None
        )
        if row is None:
            raise CaseError(f"unknown unit {args.at}")
        current_facts = row["state"]["facts"]
        current_offers = row["state"]["offers"]
        current_used = row["state"]["used"]
        blocked = row["blocked"]
    result = suggest_opportunities(
        case.U,
        case.audience,
        current_facts=current_facts,
        current_offers=current_offers,
        current_used=current_used,
        blocked=blocked,
        assume=assume,
        withhold=args.withhold,
        observer=args.observer,
        budget=args.budget,
    )
    if args.brief:
        print(format_writer_brief(result))
    else:
        print(json.dumps(result, indent=2))
