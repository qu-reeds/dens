#!/usr/bin/env python3
"""Reconstruct genuine variable-width outlines from centerline (x, y, r) splines and penstroke ribbons.

Expects `font_meta.json`, `glyph_ref.otf`, and `glyph_ref.ttf` produced by `build_temp_font.py`
in `<workdir>/candidates/stroke_recon/temp_font/`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from shapely.geometry import Point as ShPoint
from shapely.ops import unary_union
from svgpathtools import CubicBezier, Line, parse_path


def eval_cubic_1d(r0: float, r1: float, r2: float, r3: float, t: np.ndarray) -> np.ndarray:
    u = 1.0 - t
    return u**3 * r0 + 3 * u**2 * t * r1 + 3 * u * t**2 * r2 + t**3 * r3


def parse_centerline_svg(svg_path: Path, height: int, scale: float) -> list[dict]:
    """Extract exact pixel-space (x(t), y(t), r(t)) spans from a centerline pen SVG.

    Centerline emits (x_fu, -y_fu) and `data-radii` in font units.
    Algebraic inverse of `build_temp_font.py`:
      x_px = x_svg / scale, y_px = height + y_svg / scale, r_px = r_fu / scale.
    """
    tree = ET.parse(svg_path)
    root = tree.getroot()
    strokes = []
    for idx, elem in enumerate(root.iter()):
        if elem.tag.split("}")[-1] != "path":
            continue
        d = elem.attrib.get("d", "").strip()
        radii_attr = elem.attrib.get("data-radii", "").strip()
        const_w_fu = float(elem.attrib.get("stroke-width", "0"))
        if not d or not radii_attr:
            continue

        path = parse_path(d)
        r_groups = [[float(v) for v in g.split(",")] for g in radii_attr.split(";") if g.strip()]
        segs = list(path)
        if len(segs) != len(r_groups):
            raise ValueError(f"Segment/radii mismatch in {svg_path}: {len(segs)} vs {len(r_groups)}")

        spans = []
        for seg, rg in zip(segs, r_groups):
            def to_px(z: complex) -> list[float]:
                return [z.real / scale, height + z.imag / scale]

            r_px = [r / scale for r in rg]
            if isinstance(seg, Line):
                spans.append({"type": "L", "pts": [to_px(seg.start), to_px(seg.end)], "radii": r_px})
            elif isinstance(seg, CubicBezier):
                spans.append({
                    "type": "C",
                    "pts": [to_px(seg.start), to_px(seg.control1), to_px(seg.control2), to_px(seg.end)],
                    "radii": r_px,
                })
            else:
                raise ValueError(f"Unexpected segment type {type(seg)}")
        strokes.append({
            "stroke_index": idx,
            "const_preview_width_px": const_w_fu / scale,
            "n_spans": len(spans),
            "spans": spans,
        })
    return strokes


def reconstruct_envelope_from_centerline(strokes: list[dict], samples_per_span: int = 24) -> list:
    """Compute exact variable-radius disc envelope (medial-axis reconstruction) in pixel coords."""
    capsules = []
    for st in strokes:
        prev_disc = None
        for sp in st["spans"]:
            pts = sp["pts"]
            rad = sp["radii"]
            ts = np.linspace(0.0, 1.0, samples_per_span + 1)
            if sp["type"] == "L":
                xs = (1 - ts) * pts[0][0] + ts * pts[1][0]
                ys = (1 - ts) * pts[0][1] + ts * pts[1][1]
                rs = (1 - ts) * rad[0] + ts * rad[1]
            else:
                xs = eval_cubic_1d(pts[0][0], pts[1][0], pts[2][0], pts[3][0], ts)
                ys = eval_cubic_1d(pts[0][1], pts[1][1], pts[2][1], pts[3][1], ts)
                rs = eval_cubic_1d(rad[0], rad[1], rad[2], rad[3], ts)
            for k in range(len(ts)):
                r = max(float(rs[k]), 0.15)
                disc = ShPoint(float(xs[k]), float(ys[k])).buffer(r, quad_segs=16)
                capsules.append(prev_disc.union(disc).convex_hull if prev_disc is not None else disc)
                prev_disc = disc
    merged = unary_union(capsules)
    return [merged] if merged.geom_type == "Polygon" else list(merged.geoms)


def shapely_polys_to_svg(polys: list, out_svg: Path, width: int, height: int) -> None:
    parts = []
    for poly in polys:
        poly = poly.simplify(0.05, preserve_topology=True)
        for ring in [poly.exterior, *poly.interiors]:
            coords = list(ring.coords)
            if len(coords) < 3:
                continue
            parts.append(f"M{coords[0][0]:.3f} {coords[0][1]:.3f}")
            for x, y in coords[1:-1]:
                parts.append(f"L{x:.3f} {y:.3f}")
            parts.append("Z")
    d = " ".join(parts)
    out_svg.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <path d="{d}" fill="#000000" fill-rule="evenodd"/>\n'
        f'</svg>\n'
    )


def write_centerline_const_preview_svg(strokes: list[dict], out_svg: Path, width: int, height: int) -> None:
    """Save centerline's constant-width stroke preview (for diagnostic contrast only)."""
    paths = []
    for st in strokes:
        cmds = []
        for i, sp in enumerate(st["spans"]):
            pts = sp["pts"]
            if i == 0:
                cmds.append(f"M{pts[0][0]:.3f} {pts[0][1]:.3f}")
            if sp["type"] == "L":
                cmds.append(f"L{pts[1][0]:.3f} {pts[1][1]:.3f}")
            else:
                cmds.append(
                    f"C{pts[1][0]:.3f} {pts[1][1]:.3f} {pts[2][0]:.3f} {pts[2][1]:.3f} {pts[3][0]:.3f} {pts[3][1]:.3f}"
                )
        d = " ".join(cmds)
        sw = st["const_preview_width_px"]
        paths.append(
            f'  <path d="{d}" fill="none" stroke="#000000" stroke-width="{sw:.3f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    out_svg.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        + "\n".join(paths)
        + "\n</svg>\n"
    )


def run_penstroke_native(
    penstroke_bin: str,
    sr_dir: Path,
    workdir: Path,
    meta: dict,
) -> dict:
    width = int(meta["width_px"])
    height = int(meta["height_px"])
    upem = int(meta["upm"])
    char = chr(int(meta["codepoint"]))
    ttf_path = sr_dir / "temp_font" / meta["ttf"]
    out_dir = sr_dir / f"penstroke/run_{height}"

    cmd = [
        penstroke_bin, "trace",
        str(ttf_path), str(out_dir),
        "--letters", char, "--size", str(height), "--name", f"glyph_ref_{height}",
    ]
    subprocess.run(cmd, check=True)

    ps_meta = json.loads((out_dir / "metadata.json").read_text())
    pad = 40
    px_per_em = float(height) / float(upem)
    ascent_px = round(upem * px_per_em)
    dx_ps = float(pad)
    dy_ps = float(ps_meta["baseline_y"] - ascent_px)

    glyph_svgs = sorted((out_dir / "glyphs").glob("*.svg"))
    if not glyph_svgs:
        raise FileNotFoundError(f"No glyph SVG emitted by penstroke in {out_dir / 'glyphs'}")
    tree = ET.parse(glyph_svgs[0])
    root = tree.getroot()
    ribbon_paths = [
        elem.attrib["d"]
        for elem in root.iter()
        if elem.tag.split("}")[-1] == "path" and elem.attrib.get("class") == "ribbon"
    ]

    svg_out = sr_dir / "penstroke_ribbon.svg"
    svg_out.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <g transform="translate({-dx_ps:.3f},{-dy_ps:.3f})">\n'
        + "\n".join(f'    <path d="{d}" fill="#000000"/>' for d in ribbon_paths)
        + "\n  </g>\n</svg>\n"
    )

    raw_strokes = json.loads((out_dir / "strokes.json").read_text())
    mapped_strokes = [
        {
            "stroke_index": i,
            "x": [round(x - dx_ps, 3) for x in st["x"]],
            "y": [round(y - dy_ps, 3) for y in st["y"]],
            "w": [round(w, 3) for w in st["w"]],
        }
        for i, st in enumerate(raw_strokes[char])
    ]
    json_out = sr_dir / "penstroke_strokes_px.json"
    json_out.write_text(json.dumps(mapped_strokes, indent=2) + "\n")
    return {
        "n_strokes": len(mapped_strokes),
        "total_samples": sum(len(s["x"]) for s in mapped_strokes),
        "svg": str(svg_out.relative_to(workdir)),
        "json": str(json_out.relative_to(workdir)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run centerline and penstroke stroke reconstructions.")
    parser.add_argument("--workdir", type=Path, required=True, help="Experiment working directory.")
    parser.add_argument("--centerline-bin", type=str, default="centerline", help="centerline CLI executable.")
    parser.add_argument("--penstroke-bin", type=str, default="penstroke", help="penstroke CLI executable.")
    parser.add_argument("--skip-centerline-cli", action="store_true", help="Use pre-existing pen_default.svg / pen_err2.svg.")
    parser.add_argument("--skip-penstroke", action="store_true", help="Skip penstroke trace step.")
    args = parser.parse_args()

    sr_dir = args.workdir / "candidates/stroke_recon"
    cl_dir = sr_dir / "centerline"
    cl_dir.mkdir(parents=True, exist_ok=True)

    meta = json.loads((sr_dir / "temp_font/font_meta.json").read_text())
    width = int(meta["width_px"])
    height = int(meta["height_px"])
    scale = float(meta["scale_fu_per_px"])
    glyph_name = meta["glyph_name"]
    otf_path = sr_dir / "temp_font" / meta["otf"]

    if not args.skip_centerline_cli:
        subprocess.run(
            [args.centerline_bin, str(otf_path), glyph_name, "--svg", str(cl_dir / "pen_default.svg")],
            check=True,
        )
        subprocess.run(
            [args.centerline_bin, str(otf_path), glyph_name, "--shape-error", "2.0", "--svg", str(cl_dir / "pen_err2.svg")],
            check=True,
        )

    results: dict = {}
    for tag, src_name in [("centerline_var_default", "pen_default.svg"), ("centerline_var_err2", "pen_err2.svg")]:
        src_path = cl_dir / src_name
        if not src_path.exists():
            continue
        strokes = parse_centerline_svg(src_path, height=height, scale=scale)
        json_out = sr_dir / f"{tag}_splines_px.json"
        json_out.write_text(json.dumps(strokes, indent=2) + "\n")
        polys = reconstruct_envelope_from_centerline(strokes, samples_per_span=24)
        svg_out = sr_dir / f"{tag}.svg"
        shapely_polys_to_svg(polys, svg_out, width=width, height=height)
        n_spans = sum(s["n_spans"] for s in strokes)
        print(f"OK {tag}: strokes={len(strokes)}, spans={n_spans}, polys={len(polys)} -> {svg_out}")
        results[tag] = {
            "strokes": len(strokes),
            "spans": n_spans,
            "svg": str(svg_out.relative_to(args.workdir)),
            "json": str(json_out.relative_to(args.workdir)),
        }
        if tag == "centerline_var_default":
            const_svg = sr_dir / "centerline_const_preview.svg"
            write_centerline_const_preview_svg(strokes, const_svg, width=width, height=height)
            results["centerline_const_preview"] = {"svg": str(const_svg.relative_to(args.workdir))}

    if not args.skip_penstroke:
        results["penstroke_ribbon"] = run_penstroke_native(args.penstroke_bin, sr_dir, args.workdir, meta)

    (sr_dir / "manifest.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
