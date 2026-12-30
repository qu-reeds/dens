"""dens: analyse, compare and construct explanations against a graph of what supports them."""
import argparse
import json
import os
import sys
from pathlib import Path

from . import agree, construct, disclose, effects, erst, focus, ground, inventory as I, measures, packets, redact, sequences, signals, stress, suggest
from .ingest import marked, missing, srt, timed_units
from .model import Case, CaseError, dumps, read, write


def cases(paths):
    for p in paths:
        p = Path(p)
        yield from ([Case(p)] if (p / "case.json").exists() else [Case(f.parent) for f in sorted(p.rglob("case.json"))])


def problems(case):
    n, bad = len(case.edus), []
    if case.U and case.D and not case.M:
        for f in sorted(case.path.glob("M.*.json")):
            case.M = read(f)
            bad += [f"{f.name}: {b}" for b in disclose.validate(case)]
        case.M = None
    if case.D:
        bad += [f"D: {b}" for b in erst.check(case.D, n)]
        if case.has_text:
            try:
                erst.locate_signals(case.D, case.edus)
            except ValueError as e:
                bad.append(f"D: {e}")
    if case.U:
        bad += [f"U: {b}" for b in ground.validate(case.U)]
    if case.M:
        bad += [f"M: {b}" for b in disclose.validate(case)]
        bad += [f"M: {r['edge']} ({r['rel']}) presents a dependency and has no entry"
                for r in disclose.audit(case) if r["verdict"] == "unmapped" and r["inferential"]] if case.D else []
    return bad


def cmd_units(a):
    if a.srt:
        cues, skipped = srt(a.srt, a.start, a.end)
        lines = Path(a.edus).read_text(encoding="utf8").splitlines() if a.edus else None
        units = timed_units(cues, lines=lines)
        print(f"{len(cues)} cues, {skipped} sound cues or lyrics left out, {len(units)} EDUs", file=sys.stderr)
    else:
        units = marked(Path(a.edus).read_text(encoding="utf8"))
        if a.source and (gone := missing(units, Path(a.source).read_text(encoding="utf8"))):
            sys.exit(f"not in the source: {', '.join(gone)}")
    if not a.case:
        print("\n".join(u["text"] for u in units))
        return
    f = Path(a.case) / "case.json"
    meta = read(f) if f.exists() else {"id": Path(a.case).name}
    write(f, {**meta, "units": units})
    if a.srt:
        write(Path(a.case) / "units.json", {"id": meta["id"], "units": [{"id": u["id"], "text": u["text"]} for u in units]})


def cmd_validate(a):
    n = bad = 0
    for c in cases(a.case):
        ps = problems(c)
        n, bad = n + 1, bad + bool(ps)
        have = "".join(k for k in "DUMQ" if getattr(c, k))
        print(f"{'ok ' if not ps else 'BAD'} {c.id:28} {len(c.edus):3} EDUs  {have:4} {'text' if c.has_text else 'text withheld'}")
        for p in ps:
            print("     ", p)
    sys.exit(bad > 0 or n == 0)


def cmd_check_d(a):
    c = Case(a.case)
    D = read(a.file)
    ps = erst.check(D, len(c.edus))
    if c.has_text:
        ids = {u["id"] for u in c.edus}
        for s in D.get("signals", []):
            if s.get("edu") and s["edu"] not in ids:
                ps.append(f"signal {s['id']}: {s['edu']} is not an EDU")
        if not ps:
            try:
                erst.locate_signals(D, c.edus)
            except ValueError as e:
                ps.append(str(e))
        placed = {(s["edu"], s.get("text", "").lower()) for s in D.get("signals", []) if s["type"] in ("dm", "orphan")}
        for d in signals.detect([u["text"] for u in c.edus]):
            u = c.edus[d["edu"] - 1]["id"]
            if not any(e == u and (t in d["text"].lower() or d["text"].lower() in t) for e, t in placed):
                print(f"note: '{d['text']}' in {u} is usually a connective (p={d['p']}), and no signal covers it")
    print("\n".join(ps) if ps else "ok")
    sys.exit(bool(ps))


def cmd_timeline(a):
    c = Case(a.case)
    C, R = ground.index(c.U)
    c.acts = I.STRICT if a.strict else None
    T = disclose.timeline(c, a.threshold)
    rows = {r["unit"]: r for r in measures.reveals(c, a.threshold)}
    print(f"prior: {', '.join(q for q, v in T[0].answers.items() if v == 'licensed') or 'no question licensed'}")
    for s in T[1:]:
        r = rows.get(s.unit)
        if not r:
            continue
        pos = f"{int(s.pos) // 60}:{int(s.pos) % 60:02}" if "t" in c.units[c.index[s.unit]] else s.unit
        print(f"\n{pos:>6} {s.unit}")
        for x in r["disclosed"]:
            e = C.get(x) or R[x]
            print(f"        + {x} [{e['status']}] {e.get('gloss') or ' + '.join(e['premises']) + ' → ' + e['conclusion']}")
        for x in r["explained"]:
            print(f"        explains {x}" + (f", first shown {r['retro'][x]:.0f} {'s' if ':' in pos else 'units'} earlier" if x in r["retro"] else ""))
        for k, w in (("answers", "now licensed"), ("misled", "now misled"), ("excluded", "rival excluded")):
            if r[k]:
                print(f"        {w}: {', '.join(r[k])}")
    print("\nend:", ", ".join(f"{q} {v}" for q, v in T[-1].answers.items()))
    if T[-1].live:
        print("rivals still live:", ", ".join(T[-1].live))


def cmd_audit(a):
    c = Case(a.case, annotator=a.annotator)
    for r in disclose.audit(c):
        tag = "overstated " if r["overstated"] else "" if r["presented"] else "implied only "
        print(f"{r['edge']:8} {r['rel']:24} {r['verdict']:14}{tag}{','.join(r['u']) or '-':24} {r['note']}")


def cmd_profile(a):
    out = [measures.profile(c, a.threshold) for c in cases(a.case) if c.U and c.M]
    print(dumps(out) if a.json else table(out))


def table(ps):
    cols = [("case", lambda p: p["case"]), ("EDUs", lambda p: p["surface"]["edus"]),
            ("infer./EDU", lambda p: p["surface"].get("inferential_per_edu", "-")),
            ("DM/EDU", lambda p: p["surface"].get("dm_per_edu", "-")),
            ("presented", lambda p: p["linkage"]["presented"]), ("counterfeit", lambda p: p["linkage"]["counterfeit"]),
            ("overstated", lambda p: p["linkage"]["overstated"]),
            ("licensed", lambda p: f"{p['manifest']['licensed']}/{p['manifest']['questions']}"),
            ("strict", lambda p: p["manifest"]["licensed_strict"]), ("prior", lambda p: p["manifest"]["prior"]),
            ("misled", lambda p: p["manifest"]["misled"]), ("explained", lambda p: p["manifest"]["explained"]),
            ("retro", lambda p: p["manifest"]["retro"]), ("inert", lambda p: len(p["leverage"]["inert"])),
            ("live rivals", lambda p: len(p["manifest"]["rivals_live"]))]
    rows = [[n for n, _ in cols]] + [[str(f(p)) for _, f in cols] for p in ps]
    w = [max(len(r[i]) for r in rows) for i in range(len(cols))]
    return "\n".join("  ".join(x.ljust(w[i]) if i == 0 else x.rjust(w[i]) for i, x in enumerate(r)) for r in rows)


def cmd_why(a):
    c = Case(a.case)
    s = disclose.timeline(c)[-1]
    C, R = ground.index(c.U)
    for q in c.Q["questions"]:
        if a.question and q["id"] != a.question:
            continue
        print(f"\n{q['id']} {s.answers[q['id']]}: {q['text']}")
        for w in q.get("wrong", []):
            if w in s.apparent or w in s.rels:
                acts = sorted({f"{m['act']} it at {m.get('edge') or '+'.join(m['at'])}" for m in c.M["map"] if w in m.get("u", []) and m["act"] in I.DISCLOSING})
                print(f"  misled by {w}: {(C.get(w) or R[w]).get('gloss', '')} ({', '.join(acts) or 'follows from what the text gives'})")
        for g in disclose.options(q["goal"]):
            if g in R:
                print(f"  {g} {'disclosed' if g in s.rels else 'NOT disclosed'}: {R[g].get('gloss', '')}")
            elif g in s.warranted:
                print("  " + ground.show(c.U, ground.proof(c.U, s.warranted, g)).replace("\n", "\n  "))
    for q, sets in measures.bridges(c).items():
        if not a.question or q == a.question:
            print(f"\n{q} would be licensed by adding " + (" or ".join("{" + ", ".join(b) + "}" for b in sets[:4]) if sets else "nothing in U at this threshold"))


def cmd_agree(a):
    A, B = read(a.a), read(a.b)
    print(dumps(agree.discourse(A, B)))
    if a.list:
        print(dumps(agree.disagreements(A, B)))


def cmd_agree_m(a):
    print(dumps(agree.mapping(read(a.a), read(a.b))))


def cmd_packet(a):
    c = Case(a.case)
    print({"discourse": packets.discourse, "map": packets.mapping, "review": lambda c: packets.mapping(c, "review")}[a.stage](c))


def cmd_draft(a):
    from .parsers import draft
    c = Case(a.case)
    print(dumps(draft([u["text"] for u in c.edus], a.python)))


def cmd_rs4(a):
    c = Case(a.case, annotator=a.annotator)
    if c.has_text:
        erst.locate_signals(c.D, c.edus)
    print(erst.to_rs4(c.D, c.edus), end="")


def cmd_plan(a):
    c = Case(a.case)
    qs = [q for q in c.Q["questions"] if not a.questions or q["id"] in a.questions]
    p = construct.plan(c.U, c.audience, qs, a.policy, a.explain or [])
    if a.json:
        print(dumps(p))
        return
    for m in p["moves"]:
        print(f"{m['n']:3} {m['act']:8} {' '.join(m['u']):18} {m['gloss']}")
        if m["act"] == "connect":
            print(f"{'':32} present as {' / '.join(m['erst'])}" + (f"; e.g. {', '.join(m['dm'])}" if m["dm"] else "")
                  + (f"\n{'':32} only under: {m['conditions']}" if m.get("conditions") else ""))
    if p["underivable"]:
        print("U cannot support:", ", ".join(p["underivable"]))


def cmd_verify(a):
    c = Case(a.case)
    qs = [q for q in c.Q["questions"] if not a.questions or q["id"] in a.questions]
    planned = construct.plan(c.U, c.audience, qs) if a.planned else None
    r = construct.verify(Path(a.prose).read_text(encoding="utf8"), c.U, c.audience, qs, planned)
    print(dumps(r))
    sys.exit(not r["ok"])


def cmd_plain(a):
    print(construct.plain(Path(a.prose).read_text(encoding="utf8")), end="")


def cmd_stress(a):
    print(dumps({c.id: stress.run(c) for c in cases(a.case) if c.D and c.M and c.U}))


def cmd_publish(a):
    n = redact.publish(a.private, a.public)
    print(f"{a.public}: {n} strings quoted the text and were withheld")


def cmd_leakcheck(a):
    corpus = a.corpus or os.environ.get("DENS_CORPUS") or sys.exit("give --corpus or set DENS_CORPUS")
    hits = redact.leaks(a.public, corpus, a.n)
    ok = {tuple(x) for x in read(a.allow)["allow"]} if a.allow else set()
    hits = [h for h in hits if (h[0], h[2]) not in ok]
    print("\n".join(f"{f}:{i}: {w}" for f, i, w in hits) or f"no run of {a.n} words is shared with the protected sources")
    sys.exit(bool(hits))


def cmd_sequences(a):
    S = read(a.file)
    if a.against:
        print(dumps(sequences.compare(S, read(a.against))))
    elif a.summary:
        print(dumps(sequences.summary(S)))
    else:
        srt_path = Path(a.corpus or os.environ["DENS_CORPUS"]) / "blue-planet-iii" / f"{S['episode']}.en.srt"
        ps = sequences.check(S, srt_path, a.corpus or os.environ["DENS_CORPUS"])
        print("\n".join(ps) if ps else f"ok: {len(S['sequences'])} sequences")
        sys.exit(bool(ps))


def main(argv=None):
    p = argparse.ArgumentParser(prog="dens", description=__doc__)
    sub = p.add_subparsers(required=True, metavar="command")

    def add(name, fn, text, *args):
        s = sub.add_parser(name, help=text, description=text)
        for flags, kw in args:
            s.add_argument(*flags, **kw)
        s.set_defaults(fn=fn)
    one = (("case",), {})
    many = (("case",), {"nargs": "+", "help": "case directories, or a directory holding several"})
    thr = (("--threshold",), {"choices": I.STATUS[:5], "default": I.WARRANTED, "help": "weakest status that still counts as warranted"})
    ann = (("--annotator",), {"help": "read D.<name>.json"})
    qs = (("--questions",), {"nargs": "*"})
    js = (("--json",), {"action": "store_true"})
    add("units", cmd_units, "make units from marked prose, or from subtitles with cue times",
        (("--edus",), {"help": "one EDU a line; fenced blocks are exhibits"}), (("--srt",), {}), (("--start",), {"type": float}),
        (("--end",), {"type": float}), (("--source",), {"help": "check that every unit is in this file"}), (("--case",), {"help": "write to this case"}))
    add("validate", cmd_validate, "check every layer of one or more cases", many)
    add("check-d", cmd_check_d, "check one annotator's discourse file", one, (("file",), {}))
    add("packet", cmd_packet, "print the prompt for an annotation stage", (("stage",), {"choices": ["discourse", "map", "review"]}), one)
    add("draft", cmd_draft, "draft a primary tree with isanlp-rst", one, (("--python",), {"required": True, "help": "interpreter with isanlp_rst installed"}))
    add("agree", cmd_agree, "agreement between two discourse files", (("a",), {}), (("b",), {}), (("--list",), {"action": "store_true"}))
    add("agree-m", cmd_agree_m, "agreement between two maps", (("a",), {}), (("b",), {}))
    add("audit", cmd_audit, "what each presented dependency corresponds to", one, ann)
    effects.arguments(sub.add_parser("effects", help="check scoped witnesses and their disclosure order in Lean"))
    suggest.arguments(sub.add_parser("suggest", help="discover question-independent explanatory opportunities"))
    focus.arguments(sub.add_parser("focus", help="check bounded focus, retrieval costs and callbacks in Lean"))
    add("timeline", cmd_timeline, "what becomes inferable, and when", one, thr, (("--strict",), {"action": "store_true"}))
    add("why", cmd_why, "derivations of what is licensed, and what is missing from what is not", one, (("question",), {"nargs": "?"}))
    add("profile", cmd_profile, "all measures", many, thr, js)
    add("stress", cmd_stress, "perturbations with a known right answer", many)
    add("rs4", cmd_rs4, "export D for rstWeb", one, ann)
    add("plan", cmd_plan, "what to disclose, and in what order", one, qs, (("--policy",), {"choices": ["reveal", "direct"], "default": "direct"}),
        (("--explain",), {"nargs": "*", "help": "claims to show first and explain later"}), js)
    add("verify", cmd_verify, "hold aligned prose to the graph", one, (("prose",), {}), qs, (("--planned",), {"action": "store_true"}))
    add("sequences", cmd_sequences, "check, compare or summarise an episode's sequence inventory", (("file",), {}), (("--corpus",), {}),
        (("--against",), {}), (("--summary",), {"action": "store_true"}))
    add("plain", cmd_plain, "aligned prose without its tags", (("prose",), {}))
    add("publish", cmd_publish, "write the text-free half of a private case", (("private",), {}), (("public",), {}))
    add("leakcheck", cmd_leakcheck, "look for protected text in public files", (("public",), {"nargs": "?", "default": "."}),
        (("--corpus",), {}), (("-n",), {"type": int, "default": 6}), (("--allow",), {}))
    a = p.parse_args(argv)
    try:
        a.fn(a)
    except CaseError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
