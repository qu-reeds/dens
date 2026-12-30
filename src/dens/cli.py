"""dens: analyse, compare and construct explanations against a graph of what supports them."""
import argparse
import json
import os
import sys
from pathlib import Path

from . import agree, artifact, binding, construct, disclose, effects, erst, focus, ground, inventory as I, measures, packets, pipeline, redact, semantics, sequences, signals, stress, suggest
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
    for f in sorted(case.path.glob("M.*.json")) if case.M else []:
        rec = (M := read(f)).get("graph") or {}
        if rec.get("sha256"):
            g = case.path / rec["file"]
            if why := binding.file_problem(M, read(g) if g.exists() else None, name=rec["file"]):
                bad.append(f"{f.name}: {why}")
    if case.M and (ms := [f"M: {b}" for b in disclose.validate(case)]):
        bad += ms
    elif case.M:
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
    if why := unbound(c):
        sys.exit(why)
    for r in disclose.audit(c):
        tag = "overstated " if r["overstated"] else "" if r["presented"] else "implied only "
        print(f"{r['edge']:8} {r['rel']:24} {r['verdict']:14}{tag}{','.join(r['u']) or '-':24} {r['note']}")


def unbound(c):
    """Why this case's map can't be read with the graph it was loaded with, or None."""
    if not c.M:
        return None
    if c.D_name != "D.json" and binding.references(c.M) and not c.M.get("graph"):
        own = Case(c.path).D_sha
        if own and own != c.D_sha:
            return (f"graph binding mismatch: M.json is written against D.json ({own}), and {c.D_name} is {c.D_sha}. "
                    "The same edge ids name other edges there. Compare the graphs with dens agree --list")
    return binding.file_problem(c.M, c.D, c.D_sha, c.D_name)


def cmd_bind(a):
    """Record which D a case's map was written against, or move it to a changed D after checking each edge."""
    folder = Path(a.case)
    f = folder / (f"M.{a.annotator}.json" if a.annotator else "M.json")
    M, D = read(f), read(folder / a.graph)
    diff = []
    if not (M.get("graph") or {}).get("sha256"):
        M["graph"], did = binding.file_record(M, D, a.graph), "bound"
    elif M["graph"]["sha256"] == binding.file_digest(D) and set(binding.references(M)) - set(M["graph"]["edges"]):
        (M["graph"], _), did = binding.rebind_file(M, D, name=a.graph), "new entries bound"
    elif not (why := binding.file_problem(M, D, name=a.graph)):
        print(f"{f}: already bound to {a.graph} {M['graph']['sha256'][:12]}")
        return
    elif not a.rebind:
        sys.exit(f"{f}: {why}. If the map is to follow the change, use --rebind")
    else:
        (M["graph"], diff), did = binding.rebind_file(M, D, a.accept or (), a.graph), "moved"
    write(f, M)
    print(f"{f}: {did} to {a.graph} {M['graph']['sha256'][:12]}, {len(M['graph']['edges'])} edge(s)" + (f", accepted as changed: {', '.join(diff)}" if diff else ""))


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


# --- Versioned Explanation Project (`dens project`) & Pipeline (`dens pipeline`) CLI -------------


def _parse_json_options(raw_list):
    out = {}
    for item in raw_list or []:
        k, sep, v = item.partition("=")
        if not sep:
            raise CaseError(f"invalid --opt {item!r}; expected key=value")
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


def cmd_project_migrate(a):
    proj = artifact.migrate_case(a.case, project_id=a.id, corpus=a.corpus)
    errs = artifact.validate_project(proj, allow_private_text=bool(a.corpus))
    if errs:
        sys.exit("migrated project failed validation:\n" + "\n".join(errs))
    if a.out:
        out_path = artifact.save_project(a.out, proj)
        print(f"wrote {out_path} ({len(proj['renderings'])} rendering(s), digest {artifact.canonical_hash(proj)[:12]})")
    else:
        print(artifact.canonical_dumps(proj), end="")


def cmd_project_validate(a):
    proj = artifact.load_project(a.project)
    errs = artifact.validate_project(proj, strict=a.strict, allow_private_text=a.allow_private_text)
    if errs:
        print(f"BAD {proj['project']['id']} ({len(errs)} error(s))")
        for e in errs:
            print("  ", e)
        sys.exit(1)
    print(f"ok  {proj['project']['id']}  schema={proj['schema_version']}  renderings={len(proj['renderings'])}  digest={artifact.canonical_hash(proj)[:12]}")


def cmd_project_export(a):
    proj = artifact.load_project(a.project)
    written = artifact.export_legacy_case(proj, a.out, rendering_id=a.rendering, scene_id=a.scene)
    print(f"exported {len(written)} file(s) to {a.out}")


def cmd_project_rs4(a):
    proj = artifact.load_project(a.project)
    print(artifact.export_rs4(proj, a.rendering, annotator=a.annotator, scene_id=a.scene), end="")


def cmd_project_redact(a):
    proj = artifact.load_project(a.project)
    pub, sidecar = artifact.redact_project(proj, scrub_n=a.scrub_n)
    errs = artifact.validate_project(pub, allow_private_text=False)
    if errs:
        sys.exit("redacted project failed validation:\n" + "\n".join(errs))
    pub_path = artifact.save_project(a.out, pub)
    if a.sidecar:
        sp = Path(a.sidecar)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(artifact.canonical_dumps(sidecar), encoding="utf-8")
    print(f"wrote redacted public project to {pub_path} (digest {artifact.canonical_hash(pub)[:12]})")


def cmd_project_hydrate(a):
    proj = artifact.load_project(a.project)
    sidecar = read(a.sidecar)
    full = artifact.hydrate_project(proj, sidecar)
    errs = artifact.validate_project(full, allow_private_text=True)
    if errs:
        sys.exit("hydrated project failed validation:\n" + "\n".join(errs))
    out_path = artifact.save_project(a.out, full)
    print(f"wrote hydrated project to {out_path}")


def cmd_project_update(a):
    proj = artifact.load_project(a.project)
    ops_raw = read(a.ops)
    ops = ops_raw if isinstance(ops_raw, list) else ops_raw["operations"]
    updated = artifact.apply_update(
        proj,
        ops,
        actor_kind=a.actor_kind,
        actor_id=a.actor_id,
        model=a.model,
        notes=a.notes,
        allow_private_text=a.allow_private_text,
    )
    out_path = artifact.save_project(a.out or a.project, updated)
    print(f"updated {out_path} ({len(ops)} op(s), digest {artifact.canonical_hash(updated)[:12]})")


def _valid_project(path):
    proj = artifact.load_project(path)
    if errs := artifact.validate_project(proj, allow_private_text=True):
        sys.exit(f"{path} is not valid, so it can't be analysed:\n" + "\n".join(errs))
    return proj


def cmd_project_analyze(a):
    proj = _valid_project(a.project)
    opts = _parse_json_options(a.opt)
    receipt = semantics.evaluate_rendering(
        proj,
        a.rendering,
        semantics_id=a.semantics,
        audience_id=a.audience,
        schedule=a.schedule,
        options=opts,
    )
    text = artifact.canonical_dumps(receipt)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"wrote analysis receipt to {a.out}")
    else:
        print(text, end="")


def cmd_project_compare(a):
    proj = _valid_project(a.project)
    opts = _parse_json_options(a.opt)
    diff = semantics.compare_renderings(
        proj,
        a.rendering_a,
        a.rendering_b,
        semantics_id=a.semantics,
        audience_id=a.audience,
        schedule_a=a.schedule_a,
        schedule_b=a.schedule_b,
        options=opts,
    )
    if a.json:
        print(artifact.canonical_dumps(diff), end="")
        return
    dq = diff["derived_quantities"]
    print(f"{diff['project_id']}: {a.rendering_a} ({diff['from_schedule']}) -> {a.rendering_b} ({diff['to_schedule']}) [{diff['semantics']['id']}]")
    q = dq["questions"]
    for label, key in (("gained", "gained"), ("lost", "lost"), ("newly misled", "newly_misled"), ("resolved misled", "resolved_misled"), ("still implicit", "still_implicit"), ("still open", "still_open")):
        if q.get(key):
            print(f"  {label:16}: {', '.join(q[key])}")
    if dq.get("linkage_diff"):
        print("  linkage delta   :", ", ".join(f"{k}={v:+d}" for k, v in dq["linkage_diff"].items()))
    cs = dq.get("cross_scene_diff") or {}
    if cs:
        print(f"  cross-scene     : forward={cs.get('forward_delta', 0):+d}, inverted={cs.get('inverted_delta', 0):+d}")
    od = dq.get("objective_diff") or {}
    if od.get("preserved_capability_regressed"):
        print("  CAPABILITY LOST :", ", ".join(od["preserved_capability_regressed"]))
    if lost := [x for x in od.get("regressed", []) if x not in set(od.get("preserved_capability_regressed", []))]:
        print("  objectives lost :", ", ".join(lost))
    pre_unmet = [x for x in od.get("preserved_capability_unsatisfied", []) if x not in set(od.get("preserved_capability_regressed", []))]
    if pre_unmet:
        print("  capability unmet:", ", ".join(pre_unmet))
    if od.get("newly_satisfied"):
        print("  objectives won  :", ", ".join(od["newly_satisfied"]))


def cmd_project_sequence(a):
    proj = _valid_project(a.project)
    opts = _parse_json_options(a.opt)
    seq = semantics.compare_sequence(proj, a.renderings or None, semantics_id=a.semantics, audience_id=a.audience, options=opts)
    if a.json:
        print(artifact.canonical_dumps(seq), end="")
        return
    print(f"{'rendering':20} {'EDUs':>4} {'lic':>4} {'strict':>6} {'misled':>6} {'expl':>4} {'cf':>3} {'over':>4} {'obj':>5}")
    for row in seq["matrix"]:
        obj = f"{row['objectives_passed']}/{row['objectives_total']}" if row["objectives_total"] else "-"
        print(
            f"{row['rendering']:20} {str(row['edus']):>4} {str(row['licensed']):>4} "
            f"{str(row['licensed_strict']):>6} {str(row['misled']):>6} {str(row['explained']):>4} "
            f"{str(row['counterfeit']):>3} {str(row['overstated']):>4} {obj:>5}"
        )


def cmd_project_semantics(_a):
    print(artifact.canonical_dumps(semantics.list_semantics()), end="")


def cmd_pipeline_init(a):
    mf = pipeline.init_workspace(
        a.workspace,
        project_id=a.id,
        title=a.title,
        source_path=a.source,
        source_kind=a.kind,
        protected=a.protected,
        repo=a.repo,
        commit=a.commit,
        rel_path=a.rel_path,
        rendering_id=a.rendering_id,
        medium=a.medium,
        situation=a.situation,
        start=a.start,
        end=a.end,
        edus_file=a.edus,
        scenes_file=a.scenes,
    )
    print(f"initialized pipeline workspace {a.workspace} ({mf['stages']['stages/01_units.json']['summary']})")


def cmd_pipeline_machine(a):
    res = pipeline.run_machine_draft(a.workspace, parser_python=a.parser_python, dm_threshold=a.threshold)
    print(f"machine draft complete: {res['total_dms']} candidate DMs ({res['total_inferential_dms']} inferential prior)")


def cmd_pipeline_packet(a):
    path = pipeline.build_packet(a.workspace, a.stage, scene_id=a.scene, include_machine_hints=not a.no_hints, graph=a.graph)
    print(f"wrote packet {path}")


def cmd_pipeline_ingest(a):
    res = pipeline.ingest_stage(
        a.workspace,
        a.stage,
        a.input,
        annotator=a.annotator,
        scene_id=a.scene,
        actor_kind=a.actor_kind,
        actor_id=a.actor_id,
        model=a.model,
        graph=a.graph,
        accept_changed=a.accept_changed or (),
        notes=a.notes,
    )
    print(f"ingested & validated {a.stage} ({a.annotator}): {res.get('stage')}")


def cmd_pipeline_agree(a):
    res = pipeline.score_agreement(a.workspace, a.stage, a.a, a.b, scene_id=a.scene)
    print(artifact.canonical_dumps(res["metrics"]), end="")


def cmd_pipeline_assemble(a):
    proj = pipeline.assemble_project(
        a.workspace,
        output_path=a.out,
        redact_output=a.redact_out,
        sidecar_output=a.sidecar_out,
        discourse_annotator=a.discourse_annotator,
        map_annotator=a.map_annotator,
    )
    print(f"assembled {proj['project']['id']} (digest {artifact.canonical_hash(proj)[:12]})")


def cmd_pipeline_analyze(a):
    opts = _parse_json_options(a.opt)
    receipt = pipeline.analyze_workspace(
        a.workspace,
        semantics_id=a.semantics,
        schedule=a.schedule,
        options=opts,
        project_path=a.project,
    )
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(artifact.canonical_dumps(receipt), encoding="utf-8")
        print(f"wrote analysis receipt to {a.out}")
    else:
        print(artifact.canonical_dumps(receipt), end="")


def cmd_pipeline_status(a):
    print(artifact.canonical_dumps(pipeline.workspace_status(a.workspace)), end="")


def main(argv=None):
    p = argparse.ArgumentParser(prog="dens", description=__doc__)
    sub = p.add_subparsers(required=True, metavar="command")

    def add(name, fn, text, *args, parent=sub):
        s = parent.add_parser(name, help=text, description=text)
        for flags, kw in args:
            s.add_argument(*flags, **kw)
        s.set_defaults(fn=fn)
        return s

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
    add("bind", cmd_bind, "record which D a map was written against, or move it to a changed one", one,
        (("--annotator",), {"help": "bind M.<name>.json"}), (("--graph",), {"default": "D.json", "help": "the graph file"}),
        (("--rebind",), {"action": "store_true", "help": "move a bound map to this graph, checking every edge it uses"}),
        (("--accept",), {"nargs": "*", "metavar": "EDGE", "help": "edges that changed and whose entries you have re-read"}))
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

    # --- `dens project` subcommands ---
    proj_p = sub.add_parser("project", help="manage versioned dens.project.v1 explanation project artifacts")
    psub = proj_p.add_subparsers(required=True, metavar="action")
    add("migrate", cmd_project_migrate, "losslessly migrate a legacy D/U/M/Q case directory to dens.project.v1",
        (("case",), {}), (("--out",), {}), (("--id",), {}), (("--corpus",), {}), parent=psub)
    add("validate", cmd_project_validate, "validate a dens.project.v1 artifact",
        (("project",), {}), (("--strict",), {"action": "store_true"}), (("--allow-private-text",), {"action": "store_true"}), parent=psub)
    add("export", cmd_project_export, "export a dens.project.v1 artifact back to legacy D/U/M/Q layout",
        (("project",), {}), (("--out",), {"required": True}), (("--rendering",), {}), (("--scene",), {}), parent=psub)
    add("rs4", cmd_project_rs4, "export eRST discourse graph from a project rendering or scene to rs4",
        (("project",), {}), (("--rendering",), {}), (("--scene",), {}), (("--annotator",), {}), parent=psub)
    add("redact", cmd_project_redact, "strip protected text into a public artifact and private sidecar",
        (("project",), {}), (("--out",), {"required": True}), (("--sidecar",), {}), (("--scrub-n",), {"type": int, "default": 4}), parent=psub)
    add("hydrate", cmd_project_hydrate, "re-attach verified private text from a sidecar",
        (("project",), {}), (("--sidecar",), {"required": True}), (("--out",), {"required": True}), parent=psub)
    add("update", cmd_project_update, "apply incremental annotation updates from a JSON ops file",
        (("project",), {}), (("--ops",), {"required": True}), (("--out",), {}), (("--actor-kind",), {"default": "tool"}),
        (("--actor-id",), {"default": "dens.cli"}), (("--model",), {}), (("--notes",), {}),
        (("--allow-private-text",), {"action": "store_true"}), parent=psub)
    add("analyze", cmd_project_analyze, "run deterministic analysis under a registered effect semantics",
        (("project",), {}), (("--rendering",), {}), (("--semantics",), {"default": "closure.v1"}),
        (("--audience",), {}), (("--schedule",), {}), (("--opt",), {"action": "append", "default": []}), (("--out",), {}), parent=psub)
    add("compare", cmd_project_compare, "compare two renderings or disclosure schedules deterministically (zero LLM calls)",
        (("project",), {}), (("rendering_a",), {}), (("rendering_b",), {}), (("--semantics",), {"default": "closure.v1"}),
        (("--audience",), {}), (("--schedule-a",), {}), (("--schedule-b",), {}), (("--opt",), {"action": "append", "default": []}), js, parent=psub)
    add("sequence", cmd_project_sequence, "compare an ordered sequence of renderings in a project",
        (("project",), {}), (("--renderings",), {"nargs": "*"}), (("--semantics",), {"default": "closure.v1"}),
        (("--audience",), {}), (("--opt",), {"action": "append", "default": []}), js, parent=psub)
    add("semantics", cmd_project_semantics, "list registered effect semantics evaluators", parent=psub)

    # --- `dens pipeline` subcommands ---
    pipe_p = sub.add_parser("pipeline", help="run the staged executable annotation pipeline")
    qsub = pipe_p.add_subparsers(required=True, metavar="step")
    add("init", cmd_pipeline_init, "run Stage 0 (ingest) and Stage 1 (segmentation/units) into a workspace",
        (("workspace",), {}), (("--id",), {"required": True}), (("--title",), {"required": True}),
        (("--source",), {"required": True}), (("--kind",), {}), (("--protected",), {"action": "store_true"}),
        (("--repo",), {}), (("--commit",), {}), (("--rel-path",), {}), (("--rendering-id",), {"default": "primary"}),
        (("--medium",), {}), (("--situation",), {"default": ""}), (("--start",), {"type": float}), (("--end",), {"type": float}),
        (("--edus",), {}), (("--scenes",), {}), parent=qsub)
    add("machine", cmd_pipeline_machine, "run Stage 2 (connective lexicon + optional isanlp_rst draft)",
        (("workspace",), {}), (("--parser-python",), {}), (("--threshold",), {"type": float, "default": 0.4}), parent=qsub)
    add("packet", cmd_pipeline_packet, "generate a self-contained blind annotation packet for Stage 3",
        (("workspace",), {}), (("--stage",), {"choices": ["discourse", "map", "review"], "required": True}),
        (("--scene",), {}), (("--no-hints",), {"action": "store_true"}),
        (("--graph",), {"help": "for map and review: the discourse annotator whose graph to map against (default: adjudicated)"}), parent=qsub)
    add("ingest", cmd_pipeline_ingest, "validate and persist an annotator submission for Stage 3",
        (("workspace",), {}), (("--stage",), {"choices": ["discourse", "domain", "map", "cross_links"], "required": True}),
        (("--input",), {"required": True}), (("--annotator",), {"default": "a"}), (("--scene",), {}),
        (("--actor-kind",), {"default": "model"}), (("--actor-id",), {}), (("--model",), {}), (("--notes",), {}),
        (("--graph",), {"help": "for a map: the discourse annotator whose graph it was written against (default: the one in its packet)"}),
        (("--accept-changed",), {"nargs": "*", "metavar": "EDGE", "help": "for a map: edges that changed since this annotator's last map"}), parent=qsub)
    add("agree", cmd_pipeline_agree, "compute pre-adjudication agreement between two persisted annotator files",
        (("workspace",), {}), (("--stage",), {"choices": ["discourse", "map"], "required": True}),
        (("--a",), {"default": "a"}), (("--b",), {"default": "b"}), (("--scene",), {}), parent=qsub)
    add("assemble", cmd_pipeline_assemble, "assemble validated pipeline stages into a canonical dens.project.v1 artifact",
        (("workspace",), {}), (("--out",), {}), (("--redact-out",), {}), (("--sidecar-out",), {}),
        (("--discourse-annotator",), {}), (("--map-annotator",), {}), parent=qsub)
    add("analyze", cmd_pipeline_analyze, "run deterministic post-annotation analysis on a workspace",
        (("workspace",), {}), (("--semantics",), {"default": "closure.v1"}), (("--schedule",), {}),
        (("--opt",), {"action": "append", "default": []}), (("--project",), {}), (("--out",), {}), parent=qsub)
    add("status", cmd_pipeline_status, "inspect persisted stages, hashes, and resource usage of a workspace",
        (("workspace",), {}), parent=qsub)

    a = p.parse_args(argv)
    try:
        a.fn(a)
    except CaseError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
