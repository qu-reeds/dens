"""Executable annotation pipeline: raw prose or timed subtitles -> validated `dens.project.v1` -> deterministic analysis.

Every stage persists and validates its intermediate JSON/packet artifact inside a workspace directory
and appends a cryptographic audit entry (inputs, outputs, hashes, timing, peak RSS) to `manifest.json`.
Machine parsing is used where empirically justified (`dens.ingest`, `dens.signals`, optional `isanlp_rst`);
semantic judgement stages use a repeatable, blind packet protocol (`runbook/`). Everything after
annotation is 100% deterministic.
"""
from __future__ import annotations

import copy
import hashlib
import re
import resource
import time
from pathlib import Path
from typing import Any

from . import agree, binding, erst, ingest, inventory as I, packets, parsers, sequences, signals
from .artifact import (
    _legacy_discourse_to_v1,
    _legacy_map_to_v1,
    _portable_path,
    canonical_dumps,
    canonical_hash,
    load_project,
    make_stable_id,
    new_project,
    new_provenance,
    redact_project,
    save_project,
    utc_now,
    validate_project,
)
from .model import Case, CaseError, dumps, read, sha
from .semantics import evaluate_rendering


def _rss_kb() -> int:
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def _write_canonical(path: Path, obj: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = canonical_dumps(obj)
    path.write_text(text, encoding="utf-8")
    return sha(text)


def _load_manifest(ws: Path) -> dict[str, Any]:
    mf = ws / "manifest.json"
    if not mf.exists():
        raise CaseError(f"pipeline workspace not initialized: {ws} (missing manifest.json)")
    return read(mf)


def _record_stage(
    ws: Path,
    manifest: dict[str, Any],
    *,
    stage: str,
    artifact_rel: str,
    artifact_sha: str,
    status: str,
    elapsed_ms: float,
    actor: dict[str, Any],
    protocol: dict[str, Any] | None = None,
    inputs: list[dict[str, Any]] | None = None,
    target: dict[str, Any] | None = None,
    agreement: dict[str, Any] | None = None,
    summary: dict[str, Any] | None = None,
    notes: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    entry = {
        "id": f"prov_pipe_{len(manifest['history']) + 1:03d}_{stage}",
        "stage": stage,
        "timestamp": timestamp or utc_now(),
        "status": status,
        "artifact": artifact_rel,
        "artifact_sha256": artifact_sha,
        "actor": actor,
        "protocol": protocol or {"name": "dens.pipeline", "version": "1.0", "blind_to": []},
        "inputs": inputs or [],
        "target": target or {"rendering_id": manifest["rendering_id"], "scene_id": None, "layer": stage},
        "agreement": agreement,
        "metrics": {"elapsed_ms": round(elapsed_ms, 2), "peak_rss_kb": _rss_kb()},
        "summary": summary or {},
        "notes": notes,
    }
    manifest["history"].append(entry)
    manifest["stages"][artifact_rel] = {
        "stage": stage,
        "status": status,
        "sha256": artifact_sha,
        "updated_at": entry["timestamp"],
        "summary": summary or {},
    }
    _write_canonical(ws / "manifest.json", manifest)
    return entry


# --- Scene parsing helpers (series JSON or timecoded .scenes.md) ---------------------------------


def _parse_scenes_md(path: Path) -> list[dict[str, Any]]:
    """Parse timecoded scene rows (`MM'SS` or `MM:SS`) from a companion `.scenes.md` table."""
    rows = []
    time_re = re.compile(r"(\d{1,2})[’':](\d{2})")
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells:
            continue
        m = time_re.search(cells[0])
        if not m:
            continue
        t_s = int(m.group(1)) * 60 + int(m.group(2))
        title = cells[1] if len(cells) > 1 else f"Scene at {m.group(1)}:{m.group(2)}"
        rows.append({"t_start": float(t_s), "title": title})
    out = []
    for idx, row in enumerate(rows, 1):
        t_end = rows[idx]["t_start"] if idx < len(rows) else None
        out.append({
            "id": f"s{idx:02d}",
            "title": row["title"],
            "order": idx,
            "t_start": row["t_start"],
            "t_end": t_end,
            "puzzle_t": None,
            "mechanism_t": None,
            "metadata": {},
        })
    return out


def _parse_series_scenes(path: Path) -> list[dict[str, Any]]:
    data = read(path)
    out = []
    for idx, seq in enumerate(data.get("sequences", []), 1):
        out.append({
            "id": seq["id"],
            "title": seq.get("subject", seq["id"]),
            "order": idx,
            "t_start": float(sequences.sec(seq["start"])),
            "t_end": float(sequences.sec(seq["end"])),
            "puzzle_t": float(sequences.sec(seq["puzzle"])) if seq.get("puzzle") else None,
            "mechanism_t": float(sequences.sec(seq["mechanism"])) if seq.get("mechanism") else None,
            "metadata": {
                "annotator": data.get("annotator"),
                "levels": list(seq.get("levels", [])),
                "tinbergen": list(seq.get("tinbergen", [])),
                "reveal": seq.get("reveal", "none"),
                "strength": seq.get("strength", 0),
                "hedged": bool(seq.get("hedged", False)),
                "rivals": seq.get("rivals"),
                "chain": copy.deepcopy(seq.get("chain", [])),
                "note": seq.get("note"),
            },
        })
    return out


# --- Stage 0 & Stage 1: Deterministic Ingest + EDU Segmentation ----------------------------------


def init_workspace(
    workspace_dir: str | Path,
    *,
    project_id: str,
    title: str,
    source_path: str | Path,
    source_kind: str | None = None,
    protected: bool = False,
    repo: str | None = None,
    commit: str | None = None,
    rel_path: str | None = None,
    rendering_id: str = "primary",
    medium: str | None = None,
    situation: str = "",
    start: float | None = None,
    end: float | None = None,
    edus_file: str | Path | None = None,
    scenes_file: str | Path | None = None,
    scene_overrides: dict[str, dict[str, Any]] | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Run Stage 0 (ingest) and Stage 1 (segmentation/units), persisting and validating both."""
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    if done := sorted(p.name for n in ("03_discourse.*.json", "05_map.*.json", "05_cross_links.json") for p in (ws / "stages").glob(n)):
        raise CaseError(f"{ws} already holds annotations of its present units ({', '.join(done[:4])}). Start a new workspace for a new text")
    (ws / "stages").mkdir(parents=True, exist_ok=True)
    src = Path(source_path)
    if not src.exists():
        raise CaseError(f"source file not found: {src}")

    raw_bytes = src.read_bytes()
    src_sha = hashlib.sha256(raw_bytes).hexdigest()
    inferred_kind = source_kind or ("subtitle_srt" if src.suffix.lower() == ".srt" else "prose_file")
    inferred_medium = medium or (
        "documentary_episode" if (inferred_kind == "subtitle_srt" and scenes_file)
        else ("documentary_scene" if inferred_kind == "subtitle_srt" else "draft")
    )

    source_rec = {
        "id": "src_primary",
        "kind": inferred_kind,
        "rights": "protected" if protected else "public",
        "repo": repo,
        "commit": commit,
        "path": rel_path or _portable_path(src),
        "uri": None,
        "sha256": src_sha,
        "language": "en",
        "edition": None,
        "variant": None,
        "locator": {k: v for k, v in {"t_start": start, "t_end": end}.items() if v is not None},
        "notes": None,
        "extensions": {},
    }

    manifest: dict[str, Any] = {
        "pipeline_version": "dens.pipeline.v1",
        "project_id": project_id,
        "title": title,
        "rendering_id": rendering_id,
        "medium": inferred_medium,
        "situation": situation,
        "protected": protected,
        "sources": [source_rec],
        "stages": {},
        "history": [],
    }

    # --- Stage 0: Ingest ---
    raw_cues: list[dict[str, Any]] = []
    skipped_cues = 0
    raw_text: str | None = None
    scenes_raw: list[dict[str, Any]] = []

    if scenes_file:
        sp = Path(scenes_file)
        if not sp.exists():
            raise CaseError(f"scenes file not found: {sp}")
        scenes_raw = _parse_series_scenes(sp) if sp.suffix.lower() == ".json" else _parse_scenes_md(sp)
        manifest["sources"].append({
            "id": "src_scenes",
            "kind": "scene_notes" if sp.suffix.lower() != ".json" else "other",
            "rights": "protected" if (protected and sp.suffix.lower() != ".json") else "public",
            "repo": repo,
            "commit": commit,
            "path": _portable_path(sp),
            "uri": None,
            "sha256": hashlib.sha256(sp.read_bytes()).hexdigest(),
            "language": "en",
            "edition": None,
            "variant": None,
            "locator": {},
            "notes": None,
            "extensions": {},
        })

    if inferred_kind == "subtitle_srt":
        cues, skipped_cues = ingest.srt(src, start=start, end=end)
        if not cues:
            raise CaseError(f"no spoken subtitle cues extracted from {src}")
        raw_cues = [
            {"cue_index": idx, "t_start": round(a, 2), "t_end": round(b, 2), "text": txt}
            for idx, (a, b, txt) in enumerate(cues, 1)
        ]
        # Fill last scene t_end if open
        if scenes_raw and scenes_raw[-1]["t_end"] is None:
            scenes_raw[-1]["t_end"] = raw_cues[-1]["t_end"]
    else:
        raw_text = raw_bytes.decode("utf-8-sig")

    ingest_obj = {
        "stage": "ingest",
        "source": source_rec,
        "skipped_cues": skipped_cues,
        "cue_count": len(raw_cues),
        "cues": raw_cues,
        "raw_text": raw_text,
        "scenes": scenes_raw,
    }
    ingest_sha = _write_canonical(ws / "stages/00_ingest.json", ingest_obj)
    t_ingest = (time.perf_counter() - t0) * 1000.0
    _record_stage(
        ws,
        manifest,
        stage="ingest",
        artifact_rel="stages/00_ingest.json",
        artifact_sha=ingest_sha,
        status="validated",
        elapsed_ms=t_ingest,
        actor={"kind": "tool", "id": "dens.pipeline.init_workspace", "model": None, "tool": "dens.ingest"},
        inputs=[{"ref": source_rec["path"], "sha256": src_sha}],
        summary={"cue_count": len(raw_cues), "skipped_cues": skipped_cues, "scene_count": len(scenes_raw)},
        timestamp=timestamp,
    )

    # --- Stage 1: Segmentation & stable unit assignment ---
    t1 = time.perf_counter()
    units: list[dict[str, Any]] = []
    scenes_out: list[dict[str, Any]] = []
    edu_ordinal = 0

    if inferred_kind == "subtitle_srt":
        cue_tuples = [(c["t_start"], c["t_end"], c["text"]) for c in raw_cues]
        if scenes_raw:
            # Partition cues by scene windows; keep cues falling between scenes in nearest/gap or scene bounds
            assigned_cues: set[int] = set()
            for sc in scenes_raw:
                sc_id = sc["id"]
                t_a, t_b = sc["t_start"], sc["t_end"]
                sc_cue_idxs = [
                    i for i, c in enumerate(raw_cues)
                    if i not in assigned_cues and c["t_start"] >= t_a - 0.5 and (t_b is None or c["t_start"] <= t_b + 0.5)
                ]
                assigned_cues.update(sc_cue_idxs)
                sc_tuples = [cue_tuples[i] for i in sc_cue_idxs]
                override = (scene_overrides or {}).get(sc_id)
                sc_unit_ids: list[str] = []

                if override and override.get("units"):
                    # Preserve verified hand-segmented scene units (e.g. bp3-e05-skate's 44 EDUs)
                    for idx_u, ou in enumerate(override["units"], 1):
                        edu_ordinal += 1
                        uid = f"{sc_id}_{ou['id']}"
                        u_sha = ou.get("sha256") or (sha(ou["text"]) if ou.get("text") is not None else None)
                        u_rec: dict[str, Any] = {
                            "id": uid,
                            "stable_id": make_stable_id(rendering_id, uid, u_sha),
                            "ordinal": edu_ordinal,
                            "kind": ou.get("kind", "edu"),
                            "scene_id": sc_id,
                            "source_ref": "src_primary",
                            "span": {
                                "char_start": None,
                                "char_end": None,
                                "cue_start": raw_cues[sc_cue_idxs[0]]["cue_index"] if sc_cue_idxs else None,
                                "cue_end": raw_cues[sc_cue_idxs[-1]]["cue_index"] if sc_cue_idxs else None,
                            },
                            "timecode": {"t_start": ou.get("t"), "t_end": ou.get("t1")},
                            "word_count": ou.get("n", len(ou.get("text", "").split())),
                            "sha256": u_sha,
                            "supersedes": [],
                            "extensions": {"legacy_unit_id": ou["id"]},
                        }
                        if "text" in ou and ou["text"] is not None:
                            u_rec["text"] = ou["text"]
                        units.append(u_rec)
                        sc_unit_ids.append(uid)
                    depth = override.get("annotation_depth", "full_erst")
                else:
                    seg_lines = override.get("lines") if override else None
                    t_units = ingest.timed_units(sc_tuples, prefix="e", lines=seg_lines) if sc_tuples else []
                    # Map joined character spans back to cue indices
                    joined_txt, owner = ingest.joined(sc_tuples) if sc_tuples else ("", [])
                    cursor = 0
                    for idx_u, tu in enumerate(t_units, 1):
                        edu_ordinal += 1
                        uid = f"{sc_id}_e{idx_u:03d}"
                        at = joined_txt.find(tu["text"], cursor)
                        c_start = c_end = None
                        if at >= 0:
                            end_at = at + len(tu["text"])
                            cursor = end_at
                            if owner and at < len(owner) and end_at - 1 < len(owner):
                                c_start = raw_cues[sc_cue_idxs[owner[at]]]["cue_index"]
                                c_end = raw_cues[sc_cue_idxs[owner[end_at - 1]]]["cue_index"]
                        units.append({
                            "id": uid,
                            "stable_id": make_stable_id(rendering_id, uid, tu["sha256"]),
                            "ordinal": edu_ordinal,
                            "kind": "edu",
                            "scene_id": sc_id,
                            "source_ref": "src_primary",
                            "span": {
                                "char_start": at if at >= 0 else None,
                                "char_end": (at + len(tu["text"])) if at >= 0 else None,
                                "cue_start": c_start,
                                "cue_end": c_end,
                            },
                            "timecode": {"t_start": tu["t"], "t_end": tu["t1"]},
                            "word_count": tu["n"],
                            "sha256": tu["sha256"],
                            "text": tu["text"],
                            "supersedes": [],
                            "extensions": {},
                        })
                        sc_unit_ids.append(uid)
                    depth = "sequence_only" if sc.get("metadata") else "units_only"

                scenes_out.append({
                    "id": sc_id,
                    "title": sc["title"],
                    "order": sc["order"],
                    "unit_ids": sc_unit_ids,
                    "t_start": sc["t_start"],
                    "t_end": sc["t_end"],
                    "puzzle_t": sc.get("puzzle_t"),
                    "mechanism_t": sc.get("mechanism_t"),
                    "annotation_depth": depth,
                    "metadata": copy.deepcopy(sc.get("metadata", {})),
                    "extensions": {},
                })
        else:
            lines = Path(edus_file).read_text(encoding="utf-8").splitlines() if edus_file else None
            t_units = ingest.timed_units(cue_tuples, prefix="e", lines=lines)
            joined_txt, owner = ingest.joined(cue_tuples)
            cursor = 0
            for tu in t_units:
                edu_ordinal += 1
                at = joined_txt.find(tu["text"], cursor)
                c_start = c_end = None
                if at >= 0:
                    end_at = at + len(tu["text"])
                    cursor = end_at
                    if owner and at < len(owner) and end_at - 1 < len(owner):
                        c_start = raw_cues[owner[at]]["cue_index"]
                        c_end = raw_cues[owner[end_at - 1]]["cue_index"]
                units.append({
                    "id": tu["id"],
                    "stable_id": make_stable_id(rendering_id, tu["id"], tu["sha256"]),
                    "ordinal": edu_ordinal,
                    "kind": "edu",
                    "scene_id": None,
                    "source_ref": "src_primary",
                    "span": {
                        "char_start": at if at >= 0 else None,
                        "char_end": (at + len(tu["text"])) if at >= 0 else None,
                        "cue_start": c_start,
                        "cue_end": c_end,
                    },
                    "timecode": {"t_start": tu["t"], "t_end": tu["t1"]},
                    "word_count": tu["n"],
                    "sha256": tu["sha256"],
                    "text": tu["text"],
                    "supersedes": [],
                    "extensions": {},
                })
    else:
        # Raw prose: either hand-segmented edus_file (checked verbatim against raw_text) or machine rule segmenter
        assert raw_text is not None
        if edus_file:
            marked_units = ingest.marked(Path(edus_file).read_text(encoding="utf-8"))
            gone = ingest.missing(marked_units, raw_text)
            if gone:
                raise CaseError(f"edus_file departs from source on units: {', '.join(gone)}")
        else:
            cuts = [*ingest.segment(raw_text), len(raw_text)]
            marked_units = []
            idx = 0
            for a, b in zip(cuts, cuts[1:]):
                chunk = " ".join(raw_text[a:b].split())
                if chunk:
                    idx += 1
                    marked_units.append(ingest.unit(f"e{idx}", chunk, "edu"))
        cursor = 0
        for mu in marked_units:
            kind = mu.get("kind", "edu")
            if kind == "edu":
                edu_ordinal += 1
            at = raw_text.find(mu["text"], cursor)
            if at >= 0:
                cursor = at + len(mu["text"])
            units.append({
                "id": mu["id"],
                "stable_id": make_stable_id(rendering_id, mu["id"], mu["sha256"]),
                "ordinal": edu_ordinal if kind == "edu" else None,
                "kind": kind,
                "scene_id": None,
                "source_ref": "src_primary",
                "span": {
                    "char_start": at if at >= 0 else None,
                    "char_end": (at + len(mu["text"])) if at >= 0 else None,
                    "cue_start": None,
                    "cue_end": None,
                },
                "timecode": {"t_start": None, "t_end": None},
                "word_count": mu["n"],
                "sha256": mu["sha256"],
                "text": mu["text"],
                "supersedes": [],
                "extensions": {},
            })

    # Verify monotonicity of timecodes (if timed)
    timed_starts = [u["timecode"]["t_start"] for u in units if u["timecode"]["t_start"] is not None]
    if timed_starts != sorted(timed_starts):
        raise CaseError("segmented units have non-monotonic start timecodes")

    units_obj = {
        "stage": "segment",
        "rendering_id": rendering_id,
        "segmentation_method": "verified_manual" if (edus_file or scene_overrides) else "rule_draft",
        "unit_count": len(units),
        "edu_count": edu_ordinal,
        "word_count": sum(u["word_count"] for u in units if u["kind"] == "edu"),
        "scenes": scenes_out,
        "units": units,
    }
    units_sha = _write_canonical(ws / "stages/01_units.json", units_obj)
    t_seg = (time.perf_counter() - t1) * 1000.0
    _record_stage(
        ws,
        manifest,
        stage="segment",
        artifact_rel="stages/01_units.json",
        artifact_sha=units_sha,
        status="validated",
        elapsed_ms=t_seg,
        actor={"kind": "tool", "id": "dens.pipeline.init_workspace", "model": None, "tool": "dens.ingest"},
        inputs=[{"ref": "stages/00_ingest.json", "sha256": ingest_sha}],
        summary={"unit_count": len(units), "edu_count": edu_ordinal, "scene_count": len(scenes_out)},
        timestamp=timestamp,
    )
    return manifest


# --- Stage 2: Justified Machine Pre-annotation ---------------------------------------------------


def run_machine_draft(
    workspace_dir: str | Path,
    *,
    parser_python: str | None = None,
    dm_threshold: float = 0.4,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Run deterministic DM detection (`dens.signals`, F1=0.90 on GUM) + optional external RST parser draft."""
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    units_path = ws / "stages/01_units.json"
    if not units_path.exists():
        raise CaseError("missing stages/01_units.json; run init first")
    u_data = read(units_path)
    units_sha = sha(units_path.read_text(encoding="utf-8"))

    units = u_data["units"]
    scenes = u_data.get("scenes") or []
    by_id = {u["id"]: u for u in units}

    def _detect_group(group_units: list[dict[str, Any]], sid: str | None) -> dict[str, Any]:
        edus = [u for u in group_units if u["kind"] == "edu"]
        texts = [u.get("text", "") for u in edus]
        has_text = all(bool(t) for t in texts) and bool(edus)
        detected = signals.detect(texts, threshold=dm_threshold) if has_text else []
        candidates = []
        for idx, d in enumerate(detected, 1):
            u = edus[d["edu"] - 1]
            candidates.append({
                "id": f"mdm_{sid or 'r'}_{idx:03d}",
                "unit_id": u["id"],
                "edu_ordinal": d["edu"],
                "span": {"char_start": d["start"], "char_end": d["end"]},
                "text": d["text"],
                "p": round(d["p"], 3),
                "top_family": d["family"],
                "families": d["families"],
                "inferential_prior": d["family"] in ("causal", "explanation", "contingency", "purpose"),
            })
        parser_tree = None
        if parser_python and has_text and len(edus) >= 2:
            raw_d = parsers.draft(texts, parser_python)
            errs = erst.check(raw_d, len(edus))
            if errs:
                raise CaseError(f"external parser emitted invalid tree: {errs}")
            parser_tree = _legacy_discourse_to_v1(
                raw_d, edus, annotator="machine", scope="per_scene" if sid else "rendering", scene_id=sid
            )
        return {
            "scene_id": sid,
            "edus": len(edus),
            "dm_count": len(candidates),
            "inferential_dm_count": sum(1 for c in candidates if c["inferential_prior"]),
            "candidate_dms": candidates,
            "parser_tree": parser_tree,
        }

    groups = []
    if scenes:
        for sc in scenes:
            g_units = [by_id[uid] for uid in sc["unit_ids"] if uid in by_id]
            groups.append(_detect_group(g_units, sc["id"]))
    else:
        groups.append(_detect_group(units, None))

    draft_obj = {
        "stage": "machine_draft",
        "status": "machine_draft",
        "dm_lexicon": "dens.signals (GUM training counts; F1=0.90 on GUM test)",
        "dm_threshold": dm_threshold,
        "external_parser": "isanlp_rst (gumrrg)" if parser_python else None,
        "note": (
            "Candidate DMs are statistical hints only. Per docs/PARSERS.md, automatic RST parsers "
            "miss most causal/explanation relations and emit no secondary edges; full eRST requires "
            "the blind annotation protocol in Stage 3."
        ),
        "total_dms": sum(g["dm_count"] for g in groups),
        "total_inferential_dms": sum(g["inferential_dm_count"] for g in groups),
        "groups": groups,
    }
    draft_sha = _write_canonical(ws / "stages/02_machine_draft.json", draft_obj)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _record_stage(
        ws,
        manifest,
        stage="machine_draft",
        artifact_rel="stages/02_machine_draft.json",
        artifact_sha=draft_sha,
        status="validated",
        elapsed_ms=elapsed_ms,
        actor={
            "kind": "parser",
            "id": "dens.signals+isanlp_rst" if parser_python else "dens.signals",
            "model": "isanlp_rst_v3/gumrrg" if parser_python else None,
            "tool": "dens.pipeline.run_machine_draft",
        },
        inputs=[{"ref": "stages/01_units.json", "sha256": units_sha}],
        summary={
            "total_dms": draft_obj["total_dms"],
            "total_inferential_dms": draft_obj["total_inferential_dms"],
            "parser_used": bool(parser_python),
        },
        timestamp=timestamp,
    )
    return draft_obj


# --- Stage 3: Repeatable Blind LLM / Human Annotation Protocol -----------------------------------


def build_packet(
    workspace_dir: str | Path,
    stage: str,
    *,
    scene_id: str | None = None,
    include_machine_hints: bool = True,
    graph: str | None = None,
    timestamp: str | None = None,
) -> Path:
    """Build a self-contained, stage-isolated blind prompt packet from runbook + persisted stages."""
    t0 = time.perf_counter()
    if stage not in ("discourse", "map", "review"):
        raise CaseError(f"packet stage must be discourse, map, or review; got {stage!r}")
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    u_data = read(ws / "stages/01_units.json")
    units = u_data["units"]
    if scene_id:
        sc = next((s for s in u_data.get("scenes", []) if s["id"] == scene_id), None)
        if sc is None:
            raise CaseError(f"unknown scene_id {scene_id!r}")
        by_id = {u["id"]: u for u in units}
        units = [by_id[uid] for uid in sc["unit_ids"] if uid in by_id]

    if not all("text" in u and u["text"] is not None for u in units):
        raise CaseError("cannot build annotation packet without unit text (hydrate from private corpus first)")

    # Construct temporary legacy Case view for packets.py
    c = object.__new__(Case)
    c.path = ws
    c.id = f"{manifest['project_id']}:{scene_id}" if scene_id else manifest["project_id"]
    c.units = [
        {"id": u["id"], "kind": u["kind"], "n": u["word_count"], "text": u["text"]}
        for u in units
    ]
    c.meta = {"id": c.id, "situation": manifest.get("situation", ""), "units": c.units}
    c.D = c.U = c.M = c.Q = None
    c.audience = {}
    c.acts = None
    c._index()

    summary: dict[str, Any] = {}
    inputs = [{"ref": "stages/01_units.json", "sha256": sha((ws / "stages/01_units.json").read_text(encoding="utf-8"))}]
    if stage == "discourse":
        body = packets.discourse(c)
        if include_machine_hints and (ws / "stages/02_machine_draft.json").exists():
            md = read(ws / "stages/02_machine_draft.json")
            grp = next((g for g in md["groups"] if g["scene_id"] == scene_id), None)
            if grp and grp["candidate_dms"]:
                lines = [
                    "\n---\n\n## Non-binding candidate connectives (machine lexicon hints; verify from text)\n",
                    *[f"- `{d['unit_id']}`: `{d['text']}` (p={d['p']}, GUM top family: {d['top_family']})" for d in grp["candidate_dms"]],
                    "",
                ]
                body += "\n".join(lines)
        blind_to = ["U", "Q", "audience", "other_annotators"]
        rel_out = f"stages/03_discourse.{scene_id}.packet.md" if scene_id else "stages/03_discourse_packet.md"
    else:
        dom_path = ws / "stages/04_domain.json"
        if not dom_path.exists():
            raise CaseError("stage 'map'/'review' requires stages/04_domain.json first")
        dom = read(dom_path)
        c.U = dom["U"]
        c.Q = dom.get("Q")
        c.audience = dom.get("audience") or {}
        graphs = _named_graphs(ws, manifest, u_data)
        name = graph or _only_graph(graphs)
        d_file = ws / (f"stages/03_discourse.{scene_id}.{name}.json" if scene_id else f"stages/03_discourse.{name}.json")
        if name not in graphs or not d_file.exists():
            raise CaseError(f"stage 'map'/'review' requires a validated discourse file first; no graph {name!r}")
        # What the annotator is about to map against. Their submission is bound to this and to nothing newer.
        summary = {"graph": name, "graph_sha256": binding.graph_digest(graphs[name])}
        c.D = read(d_file)["legacy_D"]
        inputs.append({"ref": str(dom_path.relative_to(ws)), "sha256": sha(dom_path.read_text(encoding="utf-8"))})
        inputs.append({"ref": str(d_file.relative_to(ws)), "sha256": sha(d_file.read_text(encoding="utf-8"))})
        body = packets.mapping(c, stage=stage)
        blind_to = ["M.a"] if stage == "review" else ["M.b"]
        rel_out = f"stages/05_{stage}.{scene_id}.packet.md" if scene_id else f"stages/05_{stage}_packet.md"

    out_path = ws / rel_out
    out_path.write_text(body, encoding="utf-8")
    _record_stage(
        ws,
        manifest,
        stage=stage,
        artifact_rel=rel_out,
        artifact_sha=sha(body),
        status="packet_generated",
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        actor={"kind": "tool", "id": "dens.pipeline.build_packet", "model": None, "tool": "dens.packets"},
        protocol={"name": f"runbook/{stage}.md", "version": "1.0", "blind_to": blind_to},
        inputs=inputs,
        target={"rendering_id": manifest["rendering_id"], "scene_id": scene_id, "layer": f"{stage}_packet"},
        summary=summary,
        timestamp=timestamp,
    )
    return out_path


def ingest_stage(
    workspace_dir: str | Path,
    stage: str,
    payload: dict[str, Any] | str | Path,
    *,
    annotator: str = "a",
    scene_id: str | None = None,
    actor_kind: str = "model",
    actor_id: str | None = None,
    model: str | None = None,
    protocol_name: str | None = None,
    blind_to: list[str] | tuple[str, ...] = (),
    graph: str | None = None,
    accept_changed: list[str] | tuple[str, ...] = (),
    notes: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Validate and persist a human or LLM submission for `discourse`, `domain`, `map`, or `cross_links`.

    A map is bound to the graph it was written against: the one named by `graph`, or the one its file records, or the one
    in the packet. `accept_changed` names edges that mean something else than they did in this annotator's previous map.
    """
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    u_data = read(ws / "stages/01_units.json")

    if isinstance(payload, (str, Path)):
        src_path = Path(payload)
        raw = read(src_path)
        input_ref = [{"ref": _portable_path(src_path), "sha256": sha(src_path.read_text(encoding="utf-8"))}]
    else:
        raw = copy.deepcopy(payload)
        input_ref = [{"ref": f"inline:{stage}:{annotator}", "sha256": canonical_hash(raw)}]

    if stage == "discourse":
        units = u_data["units"]
        if scene_id:
            sc = next((s for s in u_data.get("scenes", []) if s["id"] == scene_id), None)
            if sc is None:
                raise CaseError(f"unknown scene_id {scene_id!r}")
            by_id = {u["id"]: u for u in units}
            units = [by_id[uid] for uid in sc["unit_ids"] if uid in by_id]
        edus = [u for u in units if u["kind"] == "edu"]
        # Accept legacy D format
        errs = erst.check(raw, len(edus))
        if errs:
            raise CaseError("discourse submission failed eRST validation: " + "; ".join(errs[:8]))
        file_sha = binding.file_digest(raw)  # as submitted: a map's own record of its graph uses this
        # Locate signal offsets when text is available
        legacy_edus = [
            {"id": u["id"], "text": u["text"]} for u in edus if u.get("text") is not None
        ]
        if len(legacy_edus) == len(edus):
            try:
                erst.locate_signals(raw, legacy_edus)
            except (KeyError, ValueError) as exc:
                raise CaseError(f"discourse signal alignment failed: {exc}") from exc
        v1_graph = _legacy_discourse_to_v1(
            raw, edus, annotator=annotator, scope="per_scene" if scene_id else "rendering", scene_id=scene_id
        )
        out_obj = {"stage": "discourse", "annotator": annotator, "scene_id": scene_id, "legacy_D": raw, "file_sha256": file_sha, "v1_graph": v1_graph}
        rel_out = f"stages/03_discourse.{scene_id}.{annotator}.json" if scene_id else f"stages/03_discourse.{annotator}.json"
        summary = {"relations": len(raw.get("relations", [])), "secondary": len(raw.get("secondary", [])), "signals": len(raw.get("signals", []))}
    elif stage == "domain":
        # Expects {"U": {...}, "Q": {...}, "audience": {...}, "witnesses": [...], "objectives": [...]}
        u_obj = raw.get("U") or raw
        if "claims" not in u_obj or "relations" not in u_obj:
            raise CaseError("domain submission must contain 'claims' and 'relations' (or top-level 'U')")
        # Build temporary project to run full domain validation
        tmp_proj = new_project(manifest["project_id"], manifest["title"], protected=manifest["protected"])
        tmp_proj["domain"]["completeness"] = raw.get("completeness", "complete")
        tmp_proj["domain"]["evidence"] = [
            {
                "id": e["id"], "kind": e.get("kind", "document"), "source_ref": None,
                "source": e.get("source"), "anchor": e.get("anchor"),
                "supports": e.get("supports"), "limits": e.get("limits"), "extensions": {},
            }
            for e in u_obj.get("evidence", [])
        ]
        tmp_proj["domain"]["claims"] = [
            {
                "id": c["id"], "gloss": c["gloss"], "kind": c.get("kind", "fact"),
                "status": c["status"], "uncertainty": c.get("uncertainty", "certain"),
                "conditions": c.get("conditions"), "evidence": list(c.get("evidence", [])),
                "witnesses": list(c.get("witnesses", [])), "note": c.get("note"),
                "provenance_refs": [], "extensions": copy.deepcopy(c.get("extensions", {})),
            }
            for c in u_obj.get("claims", [])
        ]
        tmp_proj["domain"]["relations"] = [
            {
                "id": r["id"], "type": r["type"], "premises": list(r["premises"]),
                "conclusion": r["conclusion"], "status": r["status"],
                "uncertainty": r.get("uncertainty", "certain"), "conditions": r.get("conditions"),
                "gloss": r.get("gloss"), "evidence": list(r.get("evidence", [])),
                "witnesses": list(r.get("witnesses", [])), "note": r.get("note"),
                "provenance_refs": [], "extensions": copy.deepcopy(r.get("extensions", {})),
            }
            for r in u_obj.get("relations", [])
        ]
        tmp_proj["domain"]["rivals"] = [
            {
                "id": v["id"], "gloss": v["gloss"],
                "excluded_by": [list(g) for g in v.get("excluded_by", [])],
                "note": v.get("note"), "provenance_refs": [], "extensions": {},
            }
            for v in u_obj.get("rivals", [])
        ]
        tmp_proj["domain"]["witnesses"] = copy.deepcopy(raw.get("witnesses", []))
        if raw.get("audience"):
            aud = copy.deepcopy(raw["audience"])
            aud.setdefault("id", "default")
            aud.setdefault("description", "")
            aud.setdefault("claims", [])
            aud.setdefault("relations", [])
            aud.setdefault("extensions", {})
            tmp_proj["audiences"] = [aud]
        if raw.get("Q"):
            tmp_proj["objectives"]["frozen_at"] = raw["Q"].get("frozen")
            tmp_proj["objectives"]["questions"] = copy.deepcopy(raw["Q"].get("questions", []))
        if raw.get("objectives"):
            tmp_proj["objectives"]["authorial"] = copy.deepcopy(raw["objectives"])
        errs = validate_project(tmp_proj, allow_private_text=True)
        if errs:
            raise CaseError("domain submission failed validation: " + "; ".join(errs[:8]))
        out_obj = {
            "stage": "domain",
            "completeness": tmp_proj["domain"]["completeness"],
            "U": u_obj,
            "Q": raw.get("Q"),
            "audience": raw.get("audience"),
            "witnesses": raw.get("witnesses", []),
            "objectives": raw.get("objectives", []),
            "v1_domain": tmp_proj["domain"],
            "v1_audiences": tmp_proj["audiences"],
            "v1_objectives": tmp_proj["objectives"],
        }
        rel_out = "stages/04_domain.json"
        summary = {
            "claims": len(u_obj["claims"]),
            "relations": len(u_obj["relations"]),
            "witnesses": len(raw.get("witnesses", [])),
            "questions": len((raw.get("Q") or {}).get("questions", [])),
        }
    elif stage == "map":
        dom_path = ws / "stages/04_domain.json"
        if not dom_path.exists():
            raise CaseError("stage 'map' requires stages/04_domain.json first")
        dom = read(dom_path)
        v1_map = _legacy_map_to_v1(raw, annotator=annotator)
        # Validate against domain and units/edges via temporary project
        tmp_proj = new_project(manifest["project_id"], manifest["title"], protected=manifest["protected"])
        tmp_proj["domain"] = copy.deepcopy(dom["v1_domain"])
        tmp_proj["audiences"] = copy.deepcopy(dom["v1_audiences"])
        tmp_proj["objectives"] = copy.deepcopy(dom["v1_objectives"])
        rel_out = f"stages/05_map.{annotator}.json"
        name, target_graph = _graph_for_map(ws, manifest, u_data, raw, v1_map, graph)
        changed_edges: list[str] = []
        if target_graph:
            v1_map["graph_binding"] = binding.bind(v1_map, target_graph, name)
            if (ws / rel_out).exists():
                old = read(ws / rel_out)["v1_map"].get("graph_binding") or {}
                shared = [x for x in binding.references(v1_map) if x in old.get("edges", {})]
                changed_edges = binding.check_changes(old.get("edges", {}), target_graph, shared, accept_changed, f"map {annotator}")
                if old.get("sha256") and old["sha256"] != v1_map["graph_binding"]["sha256"]:
                    v1_map["graph_binding"]["rebound"] = [*old.get("rebound", []), {
                        "digest": binding.DIGEST, "from": old["sha256"], "to": v1_map["graph_binding"]["sha256"], "changed": changed_edges}]
        checked = copy.deepcopy(v1_map)
        if checked["graph_binding"] and target_graph:
            checked["graph_binding"]["graph"] = "primary"
        tmp_proj["renderings"] = [{
            "id": manifest["rendering_id"],
            "title": manifest["title"],
            "medium": manifest["medium"],
            "situation": manifest.get("situation", ""),
            "source_ref": None,
            "source_locator": {},
            "default_audience_ref": tmp_proj["audiences"][0]["id"] if tmp_proj["audiences"] else None,
            "parent_rendering_id": None,
            "rights": {"status": "protected" if manifest["protected"] else "public", "text_policy": "inline"},
            "scenes": u_data.get("scenes", []),
            "units": u_data["units"],
            "discourse": {"status": "adjudicated" if target_graph else "unannotated", "primary": target_graph, "drafts": {}, "extensions": {}},
            "correspondence": {"status": "draft", "primary": checked, "drafts": {}, "extensions": {}},
            "disclosure": {"order": [u["id"] for u in u_data["units"]], "policy": "charitable", "custom_schedules": {}, "extensions": {}},
            "cross_links": [],
            "extensions": {},
        }]
        errs = validate_project(tmp_proj, allow_private_text=True)
        if errs:
            raise CaseError("map submission failed validation: " + "; ".join(errs[:8]))
        out_obj = {"stage": "map", "annotator": annotator, "legacy_M": raw, "v1_map": v1_map}
        summary = {"entries": len(v1_map["entries"]), "graph": name, "changed_edges": changed_edges,
                   "graph_sha256": (v1_map["graph_binding"] or {}).get("sha256")}
    elif stage == "cross_links":
        links = raw.get("cross_links") if isinstance(raw, dict) else raw
        if not isinstance(links, list):
            raise CaseError("cross_links submission must be a list or {'cross_links': [...]}")
        dom_path = ws / "stages/04_domain.json"
        dom = read(dom_path) if dom_path.exists() else None
        tmp_proj = new_project(manifest["project_id"], manifest["title"], protected=manifest["protected"])
        if dom:
            tmp_proj["domain"] = copy.deepcopy(dom["v1_domain"])
        tmp_proj["renderings"] = [{
            "id": manifest["rendering_id"],
            "title": manifest["title"],
            "medium": manifest["medium"],
            "situation": "",
            "source_ref": None,
            "source_locator": {},
            "default_audience_ref": None,
            "parent_rendering_id": None,
            "rights": {"status": "protected" if manifest["protected"] else "public", "text_policy": "inline"},
            "scenes": u_data.get("scenes", []),
            "units": u_data["units"],
            "discourse": {"status": "unannotated", "primary": None, "drafts": {}, "extensions": {}},
            "correspondence": {"status": "unannotated", "primary": None, "drafts": {}, "extensions": {}},
            "disclosure": {"order": [u["id"] for u in u_data["units"]], "policy": "charitable", "custom_schedules": {}, "extensions": {}},
            "cross_links": links,
            "extensions": {},
        }]
        errs = validate_project(tmp_proj, allow_private_text=True)
        if errs:
            raise CaseError("cross_links submission failed validation: " + "; ".join(errs[:8]))
        out_obj = {"stage": "cross_links", "cross_links": links}
        rel_out = "stages/05_cross_links.json"
        summary = {"cross_links": len(links)}
    else:
        raise CaseError(f"unknown ingest stage {stage!r}")

    out_sha = _write_canonical(ws / rel_out, out_obj)
    prov_stage = "cross_link" if stage == "cross_links" else ("ground" if stage == "domain" else stage)
    _record_stage(
        ws,
        manifest,
        stage=prov_stage,
        artifact_rel=rel_out,
        artifact_sha=out_sha,
        status="validated",
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        actor={"kind": actor_kind, "id": actor_id or annotator, "model": model, "tool": "dens.pipeline.ingest_stage"},
        protocol={"name": protocol_name or f"runbook/{stage}.md", "version": "1.0", "blind_to": list(blind_to)},
        inputs=input_ref,
        target={"rendering_id": manifest["rendering_id"], "scene_id": scene_id, "layer": f"{stage}.{annotator}"},
        summary=summary,
        notes=notes,
        timestamp=timestamp,
    )
    return out_obj


def score_agreement(
    workspace_dir: str | Path,
    stage: str,
    annotator_a: str = "a",
    annotator_b: str = "b",
    *,
    scene_id: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Compute pre-adjudication agreement between two persisted annotator submissions."""
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    if stage == "discourse":
        fa = ws / (f"stages/03_discourse.{scene_id}.{annotator_a}.json" if scene_id else f"stages/03_discourse.{annotator_a}.json")
        fb = ws / (f"stages/03_discourse.{scene_id}.{annotator_b}.json" if scene_id else f"stages/03_discourse.{annotator_b}.json")
        if not fa.exists() or not fb.exists():
            raise CaseError(f"missing discourse submissions for agreement: {fa.name}, {fb.name}")
        da, db = read(fa)["legacy_D"], read(fb)["legacy_D"]
        result = {"stage": "discourse", "scene_id": scene_id, "a": annotator_a, "b": annotator_b, "metrics": agree.discourse(da, db), "disagreements": agree.disagreements(da, db)}
        rel_out = f"stages/03_agree.{scene_id}.{annotator_a}_{annotator_b}.json" if scene_id else f"stages/03_agree.{annotator_a}_{annotator_b}.json"
    elif stage == "map":
        fa = ws / f"stages/05_map.{annotator_a}.json"
        fb = ws / f"stages/05_map.{annotator_b}.json"
        if not fa.exists() or not fb.exists():
            raise CaseError(f"missing map submissions for agreement: {fa.name}, {fb.name}")
        ma, mb = read(fa)["legacy_M"], read(fb)["legacy_M"]
        result = {"stage": "map", "a": annotator_a, "b": annotator_b, "metrics": agree.mapping(ma, mb)}
        rel_out = f"stages/05_agree.{annotator_a}_{annotator_b}.json"
    else:
        raise CaseError(f"agreement supported for 'discourse' or 'map', got {stage!r}")

    out_sha = _write_canonical(ws / rel_out, result)
    _record_stage(
        ws,
        manifest,
        stage="review",
        artifact_rel=rel_out,
        artifact_sha=out_sha,
        status="validated",
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        actor={"kind": "tool", "id": "dens.agree", "model": None, "tool": "dens.pipeline.score_agreement"},
        inputs=[
            {"ref": str(fa.relative_to(ws)), "sha256": sha(fa.read_text(encoding="utf-8"))},
            {"ref": str(fb.relative_to(ws)), "sha256": sha(fb.read_text(encoding="utf-8"))},
        ],
        target={"rendering_id": manifest["rendering_id"], "scene_id": scene_id, "layer": f"{stage}.agreement"},
        agreement=result["metrics"],
        timestamp=timestamp,
    )
    return result


# --- Stage 4: Deterministic Assembly & Analysis --------------------------------------------------


def _collect_discourse_graphs(
    ws: Path,
    manifest: dict[str, Any],
    u_data: dict[str, Any],
    *,
    preferred: str | None = None,
    fallback: str | None = None,
) -> dict[str, Any]:
    """Assemble primary and draft discourse graphs from persisted stage 03 files (rendering or per-scene).

    Reads `annotator` and `scene_id` from inside the persisted stage JSON rather than splitting
    filenames on dots, so annotator IDs such as `gpt-5.4` or `claude-opus-4.6` are preserved intact.
    """
    stages_dir = ws / "stages"
    scenes = u_data.get("scenes") or []
    drafts: dict[str, Any] = {}
    primary: dict[str, Any] | None = None
    target_primary = preferred or "adjudicated"

    if scenes:
        per_ann: dict[str, list[dict[str, Any]]] = {}
        for f in sorted(stages_dir.glob("03_discourse.*.json")):
            obj = read(f)
            if obj.get("stage") != "discourse" or not obj.get("scene_id"):
                continue
            ann = obj.get("annotator")
            if not ann:
                continue
            per_ann.setdefault(ann, []).append(obj["v1_graph"])

        def _merge_scene_graphs(graphs: list[dict[str, Any]], ann_name: str) -> dict[str, Any]:
            return {
                "annotator": ann_name,
                "provenance_ref": None,
                "scope": "per_scene",
                "relations": [r for g in graphs for r in g.get("relations", [])],
                "secondary": [e for g in graphs for e in g.get("secondary", [])],
                "signals": [s for g in graphs for s in g.get("signals", [])],
                "notes": [n for g in graphs for n in g.get("notes", [])],
            }

        for ann, gs in sorted(per_ann.items()):
            merged = _merge_scene_graphs(gs, ann)
            if ann == target_primary:
                primary = merged
            else:
                drafts[ann] = merged
        if primary is None and fallback and fallback in drafts:
            primary = copy.deepcopy(drafts[fallback])
        elif primary is None and drafts:
            first_key = next(iter(drafts))
            primary = copy.deepcopy(drafts[first_key])
    else:
        for f in sorted(stages_dir.glob("03_discourse.*.json")):
            obj = read(f)
            if obj.get("stage") != "discourse" or obj.get("scene_id"):
                continue
            ann = obj.get("annotator")
            if not ann:
                continue
            if ann == target_primary:
                primary = obj["v1_graph"]
            else:
                drafts[ann] = obj["v1_graph"]
        if primary is None and fallback and fallback in drafts:
            primary = copy.deepcopy(drafts[fallback])
        elif primary is None and drafts:
            first_key = next(iter(drafts))
            primary = copy.deepcopy(drafts[first_key])

    return {"primary": primary, "drafts": drafts}


def _named_graphs(ws: Path, manifest: dict[str, Any], u_data: dict[str, Any]) -> dict[str, Any]:
    """Every submitted graph by annotator, with per-scene graphs merged as assembly merges them."""
    got = _collect_discourse_graphs(ws, manifest, u_data)
    out = dict(got["drafts"])
    if got["primary"] and got["primary"].get("annotator") == "adjudicated":
        out["adjudicated"] = got["primary"]
    return out


def _only_graph(graphs: dict[str, Any]) -> str:
    """The adjudicated graph, or the only one there is. With several and none adjudicated, someone has to say."""
    if "adjudicated" in graphs:
        return "adjudicated"
    if len(graphs) == 1:
        return next(iter(graphs))
    raise CaseError(
        f"several graphs and none adjudicated ({', '.join(sorted(graphs))}): name one with --graph" if graphs
        else "stage 'map'/'review' requires a validated discourse file first"
    )


def _graph_for_map(
    ws: Path, manifest: dict[str, Any], u_data: dict[str, Any], raw: dict[str, Any], v1_map: dict[str, Any], named: str | None
) -> tuple[str | None, dict[str, Any] | None]:
    """The graph a submitted map was written against, from something that says so. Never guessed from ids that resolve."""
    graphs = _named_graphs(ws, manifest, u_data)
    record = (raw.get("graph") or {}).get("sha256")
    if named and named not in graphs:
        raise CaseError(f"no graph {named!r}; submitted: {', '.join(sorted(graphs)) or 'none'}")
    if record:
        stage_files = [read(f) for f in sorted((ws / "stages").glob("03_discourse.*.json"))]
        match = [o["annotator"] for o in stage_files if o.get("file_sha256") == record and not o.get("scene_id")]
        if not match or (named and named not in match):
            raise CaseError(f"map submission: graph binding mismatch. It was written against {record}, "
                            f"which is not {'graph ' + named if named else 'any submitted graph'}")
        name = named or ("adjudicated" if "adjudicated" in match else match[0])
        return name, graphs[name]
    if named:
        return named, graphs[named]
    if (raw.get("graph") or {}).get("unbound") and binding.references(v1_map):
        raise CaseError("map submission says it is unbound: name the graph it was written against with --graph")
    packets_made = [h["summary"] for h in manifest["history"]
                    if h["status"] == "packet_generated" and (h.get("summary") or {}).get("graph_sha256")]
    given = {(p["graph"], p["graph_sha256"]) for p in packets_made}
    if len(given) == 1:
        name, digest = given.pop()
        now = binding.graph_digest(graphs[name]) if name in graphs else "absent"
        if now != digest:
            raise CaseError(f"map submission: graph binding mismatch. Its packet showed {name} at {digest}, which is now {now}. "
                            "If the map was written against the new one, say so with --graph. If not, map it again from a new packet and name the graph then")
        return name, graphs[name]
    if not binding.references(v1_map):
        name = "adjudicated" if "adjudicated" in graphs else (next(iter(graphs)) if len(graphs) == 1 else None)
        return name, graphs.get(name) if name else None
    raise CaseError(
        "map submission has edge references and nothing says which graph they were written against"
        + (" (packets showed more than one)" if given else "") + ": name it with --graph"
    )


def _place_binding(cmap: dict[str, Any], graphs: dict[str, Any], prefer: str, label: str) -> None:
    """Point a map's binding at where its graph sits in the project. The digest is matched, never replaced."""
    bound = cmap.get("graph_binding")
    if not bound or not bound.get("sha256"):
        return
    held = {k: binding.graph_digest(g) for k, g in graphs.items() if g}
    order = [prefer] if label == "primary" else [prefer, bound["graph"], *sorted(held)]
    name = next((k for k in order if held.get(k) == bound["sha256"]), None)
    if name is None:
        have = ", ".join(f"{k} {held[k]}" for k in dict.fromkeys(order) if k in held) or "no graph"
        raise CaseError(f"map {label}: graph binding mismatch. It was written against {bound['graph']} at {bound['sha256']}; "
                        f"the project has {have}. Submit the map again against the graph it is to be read with")
    bound["graph"] = name


def assemble_project(
    workspace_dir: str | Path,
    *,
    output_path: str | Path | None = None,
    redact_output: str | Path | None = None,
    sidecar_output: str | Path | None = None,
    discourse_annotator: str | None = None,
    map_annotator: str | None = None,
    custom_schedules: dict[str, list[str]] | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Deterministically assemble all validated persisted stages into a canonical `dens.project.v1` artifact."""
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    u_data = read(ws / "stages/01_units.json")

    proj = new_project(
        manifest["project_id"],
        manifest["title"],
        description=manifest.get("situation", ""),
        protected=manifest["protected"],
        notice="protected: text confined to private corpus" if manifest["protected"] else None,
    )
    if manifest["protected"]:
        proj["project"]["rights"]["text_policy"] = "inline"  # private workspace copy before redaction
    proj["sources"] = copy.deepcopy(manifest["sources"])

    # Domain (U), audiences, objectives (Q + authorial)
    dom_path = ws / "stages/04_domain.json"
    if dom_path.exists():
        dom = read(dom_path)
        proj["domain"] = copy.deepcopy(dom["v1_domain"])
        proj["audiences"] = copy.deepcopy(dom["v1_audiences"])
        proj["objectives"] = copy.deepcopy(dom["v1_objectives"])

    # Discourse (D)
    d_collected = _collect_discourse_graphs(ws, manifest, u_data, preferred=discourse_annotator)
    d_primary = d_collected["primary"]
    d_drafts = d_collected["drafts"]
    if d_primary:
        has_partial_scenes = bool(u_data.get("scenes")) and any(
            s.get("annotation_depth") != "full_erst" for s in u_data.get("scenes", [])
        )
        d_status = "partial" if has_partial_scenes else ("adjudicated" if d_primary.get("annotator") == "adjudicated" else "complete")
    elif (ws / "stages/02_machine_draft.json").exists():
        d_status = "machine_draft"
    else:
        d_status = "unannotated"

    # Correspondence (M) — read annotator from JSON payload so dotted IDs work
    m_primary = None
    m_drafts: dict[str, Any] = {}
    for mf in sorted((ws / "stages").glob("05_map.*.json")):
        obj = read(mf)
        if obj.get("stage") != "map":
            continue
        ann = obj.get("annotator") or mf.name[len("05_map."):-5]
        if ann == (map_annotator or "adjudicated"):
            m_primary = obj["v1_map"]
        else:
            m_drafts[ann] = obj["v1_map"]
    if m_primary is None and m_drafts:
        first_k = next(iter(m_drafts))
        m_primary = copy.deepcopy(m_drafts[first_k])
    placed = {**d_drafts, **({"primary": d_primary} if d_primary else {})}
    if m_primary:
        _place_binding(m_primary, placed, "primary", "primary")
    for ann, m_draft in m_drafts.items():
        _place_binding(m_draft, placed, "primary", ann)
    m_status = "adjudicated" if (m_primary and m_primary.get("annotator") == "adjudicated") else ("complete" if m_primary else "unannotated")

    # Cross-links
    xl_path = ws / "stages/05_cross_links.json"
    cross_links = read(xl_path)["cross_links"] if xl_path.exists() else []

    # Machine DM summary attached as non-binding extension metadata (keeping D clean!)
    machine_ext: dict[str, Any] = {}
    md_path = ws / "stages/02_machine_draft.json"
    if md_path.exists():
        md = read(md_path)
        machine_ext["machine_draft_summary"] = {
            "dm_lexicon": md["dm_lexicon"],
            "dm_threshold": md["dm_threshold"],
            "external_parser": md["external_parser"],
            "total_dms": md["total_dms"],
            "total_inferential_dms": md["total_inferential_dms"],
            "per_scene": [
                {"scene_id": g["scene_id"], "edus": g["edus"], "dm_count": g["dm_count"], "inferential_dm_count": g["inferential_dm_count"]}
                for g in md["groups"]
            ],
        }

    rendering = {
        "id": manifest["rendering_id"],
        "title": manifest["title"],
        "medium": manifest["medium"],
        "situation": manifest.get("situation", ""),
        "source_ref": "src_primary",
        "source_locator": {},
        "default_audience_ref": proj["audiences"][0]["id"] if proj["audiences"] else None,
        "parent_rendering_id": None,
        "rights": {
            "status": "protected" if manifest["protected"] else "public",
            "text_policy": "inline",
            "notice": proj["project"]["rights"]["notice"],
        },
        "scenes": copy.deepcopy(u_data.get("scenes", [])),
        "units": copy.deepcopy(u_data["units"]),
        "discourse": {
            "status": d_status,
            "primary": d_primary,
            "drafts": d_drafts,
            "extensions": machine_ext,
        },
        "correspondence": {
            "status": m_status,
            "primary": m_primary,
            "drafts": m_drafts,
            "extensions": {},
        },
        "disclosure": {
            "order": [u["id"] for u in u_data["units"]],
            "policy": "charitable",
            "custom_schedules": copy.deepcopy(custom_schedules or {}),
            "extensions": {},
        },
        "cross_links": cross_links,
        "extensions": {},
    }
    proj["renderings"] = [rendering]

    # Attach deterministic provenance ledger from pipeline history.
    # Runtime timing/RSS stay in workspace `manifest.json` so identical pipeline runs
    # with a fixed timestamp yield byte-for-byte identical project digests.
    for h in manifest["history"]:
        det_metrics = {
            k: v for k, v in (h.get("metrics") or {}).items()
            if k not in ("elapsed_ms", "peak_rss_kb")
        }
        proj["provenance"].append(new_provenance(
            h["id"],
            h["stage"],
            actor_kind=h["actor"]["kind"],
            actor_id=h["actor"]["id"],
            model=h["actor"].get("model"),
            tool=h["actor"].get("tool"),
            protocol_name=h["protocol"]["name"],
            protocol_version=h["protocol"]["version"],
            blind_to=h["protocol"].get("blind_to", []),
            inputs=h.get("inputs", []),
            target=h.get("target"),
            agreement=h.get("agreement"),
            metrics=det_metrics,
            notes=h.get("notes"),
            timestamp=h["timestamp"],
        ))

    errs = validate_project(proj, allow_private_text=True)
    if errs:
        raise CaseError("assembled project failed validation: " + "; ".join(errs[:10]))

    proj_sha = _write_canonical(ws / "stages/06_project.json", proj)
    if output_path:
        save_project(output_path, proj)

    result = proj
    if redact_output:
        pub, sidecar = redact_project(proj, timestamp=timestamp)
        pub_errs = validate_project(pub, allow_private_text=False)
        if pub_errs:
            raise CaseError("redacted public project failed validation: " + "; ".join(pub_errs[:10]))
        save_project(redact_output, pub)
        if sidecar_output:
            _write_canonical(Path(sidecar_output), sidecar)
        result = pub

    _record_stage(
        ws,
        manifest,
        stage="update",
        artifact_rel="stages/06_project.json",
        artifact_sha=proj_sha,
        status="validated",
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        actor={"kind": "tool", "id": "dens.pipeline.assemble_project", "model": None, "tool": "dens.pipeline"},
        inputs=[{"ref": k, "sha256": v["sha256"]} for k, v in sorted(manifest["stages"].items()) if k != "stages/06_project.json"],
        summary={
            "project_digest": canonical_hash(proj),
            "redacted": bool(redact_output),
            "units": len(rendering["units"]),
            "scenes": len(rendering["scenes"]),
            "cross_links": len(cross_links),
        },
        timestamp=timestamp,
    )
    return result


def analyze_workspace(
    workspace_dir: str | Path,
    *,
    semantics_id: str = "closure.v1",
    schedule: str | None = None,
    options: dict[str, Any] | None = None,
    project_path: str | Path | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Run 100% deterministic post-annotation analysis and persist `stages/07_analysis.json`."""
    t0 = time.perf_counter()
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    proj_file = Path(project_path) if project_path else (ws / "stages/06_project.json")
    proj = load_project(proj_file)
    receipt = evaluate_rendering(
        proj,
        manifest["rendering_id"],
        semantics_id=semantics_id,
        schedule=schedule,
        options=options,
    )
    out_sha = _write_canonical(ws / "stages/07_analysis.json", receipt)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _record_stage(
        ws,
        manifest,
        stage="update",
        artifact_rel="stages/07_analysis.json",
        artifact_sha=out_sha,
        status="validated",
        elapsed_ms=elapsed_ms,
        actor={"kind": "tool", "id": f"dens.semantics.{semantics_id}", "model": None, "tool": "dens.pipeline.analyze_workspace"},
        inputs=[{"ref": _portable_path(proj_file, ws), "sha256": receipt["project_digest"]}],
        summary={"semantics": semantics_id, "project_digest": receipt["project_digest"]},
        timestamp=timestamp,
    )
    return receipt


def workspace_status(workspace_dir: str | Path) -> dict[str, Any]:
    ws = Path(workspace_dir)
    manifest = _load_manifest(ws)
    return {
        "project_id": manifest["project_id"],
        "rendering_id": manifest["rendering_id"],
        "protected": manifest["protected"],
        "stages": manifest["stages"],
        "history_count": len(manifest["history"]),
        "total_elapsed_ms": round(sum(h["metrics"]["elapsed_ms"] for h in manifest["history"]), 2),
        "peak_rss_kb": max((h["metrics"]["peak_rss_kb"] for h in manifest["history"]), default=0),
    }
