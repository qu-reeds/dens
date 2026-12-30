#!/usr/bin/env python3
"""Reusable parametric-engine benchmark harness for:
  1. kurbo-curve-fit-stroke (`curve_fitter` Rust CLI: G2 Hobby/Levien splines + symmetric widths)
  2. whateverfont (`Pen` + `Stroke(Node(p, wl, wr))` + optional elliptical ball terminals + skia-pathops union)

Takes any user-supplied `--anatomy-json` defining initial stroke knots, widths, shared joins,
and optional elliptical terminals, so no reference-specific coordinates are hardcoded.

Expected `--anatomy-json` schema:
{
  "pen": {"vertical": 36.0, "contrast": 0.40, "angle_deg": -28.0},
  "strokes": [
    {
      "name": "stroke_0",
      "pts": [[x0, y0], [x1, y1], ...],
      "widths": [w0, w1, ...],
      "point_types": ["Smooth", ...]   // optional, for kurbo
    }
  ],
  "balls": {                           // optional
    "ball_0": [cx, cy, rx, ry, angle_deg]
  }
}
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pathops
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
from svgpathtools import CubicBezier, Line, parse_path
from whateverfont.stroke import Cap, Node, Pen, Stroke, expand as wf_expand

KAPPA = 4.0 * (math.sqrt(2.0) - 1.0) / 3.0


def load_ref_targets(ref_alpha_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    alpha = np.load(ref_alpha_path).astype(np.float64)
    mask = alpha >= 0.5
    sdf = distance_transform_edt(~mask) - distance_transform_edt(mask)
    return alpha, mask, sdf


def contours_to_skia_path(contours: list) -> pathops.Path:
    sk = pathops.Path()
    for c in contours:
        if not c:
            continue
        p0 = c[0][0]
        sk.moveTo(p0.real, p0.imag)
        for seg in c:
            if len(seg) == 2:
                sk.lineTo(seg[1].real, seg[1].imag)
            elif len(seg) == 4:
                sk.cubicTo(seg[1].real, seg[1].imag, seg[2].real, seg[2].imag, seg[3].real, seg[3].imag)
        sk.close()
    return sk


def svg_d_to_skia_path(d: str) -> pathops.Path:
    sk = pathops.Path()
    if not d.strip():
        return sk
    p = parse_path(d)
    for sub in p.continuous_subpaths():
        segs = list(sub)
        if not segs:
            continue
        sk.moveTo(segs[0].start.real, segs[0].start.imag)
        for s in segs:
            if isinstance(s, Line):
                sk.lineTo(s.end.real, s.end.imag)
            elif isinstance(s, CubicBezier):
                sk.cubicTo(s.control1.real, s.control1.imag, s.control2.real, s.control2.imag, s.end.real, s.end.imag)
        sk.close()
    return sk


def ellipse_contour(cx: float, cy: float, rx: float, ry: float, angle_deg: float) -> list:
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)

    def pt(u: float, v: float) -> complex:
        return complex(cx + u * ct - v * st, cy + u * st + v * ct)

    kx, ky = rx * KAPPA, ry * KAPPA
    p0, p1, p2, p3 = pt(rx, 0), pt(0, ry), pt(-rx, 0), pt(0, -ry)
    return [
        (p0, pt(rx, ky), pt(kx, ry), p1),
        (p1, pt(-kx, ry), pt(-rx, ky), p2),
        (p2, pt(-rx, -ky), pt(-kx, -ry), p3),
        (p3, pt(kx, -ry), pt(rx, -ky), p0),
    ]


def skia_path_to_svg_d(sk: pathops.Path) -> str:
    parts = []
    for verb, pts in sk:
        if verb == pathops.PathVerb.MOVE:
            parts.append(f"M{pts[0][0]:.3f} {pts[0][1]:.3f}")
        elif verb == pathops.PathVerb.LINE:
            parts.append(f"L{pts[0][0]:.3f} {pts[0][1]:.3f}")
        elif verb == pathops.PathVerb.CUBIC:
            parts.append(
                f"C{pts[0][0]:.3f} {pts[0][1]:.3f} {pts[1][0]:.3f} {pts[1][1]:.3f} {pts[2][0]:.3f} {pts[2][1]:.3f}"
            )
        elif verb == pathops.PathVerb.QUAD:
            parts.append(f"Q{pts[0][0]:.3f} {pts[0][1]:.3f} {pts[1][0]:.3f} {pts[1][1]:.3f}")
        elif verb == pathops.PathVerb.CLOSE:
            parts.append("Z")
    return " ".join(parts)


def skia_union_paths(paths: list[pathops.Path]) -> pathops.Path:
    acc: pathops.Path | None = None
    for p in paths:
        if len(list(p)) == 0:
            continue
        clean = pathops.simplify(p, fix_winding=True, keep_starting_points=False)
        acc = clean if acc is None else pathops.op(acc, clean, pathops.PathOp.UNION)
    return pathops.simplify(acc, fix_winding=True, keep_starting_points=False) if acc is not None else pathops.Path()


def write_svg_from_skia(sk: pathops.Path, out_svg: Path, width: int, height: int) -> None:
    d = skia_path_to_svg_d(sk)
    out_svg.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <path d="{d}" fill="#000000" fill-rule="nonzero"/>\n'
        f'</svg>\n'
    )


def rasterize_skia_mask(sk: pathops.Path, width: int, height: int, scale: float = 0.5) -> np.ndarray:
    sw, sh = int(round(width * scale)), int(round(height * scale))
    im = Image.new("L", (sw, sh), 0)
    draw = ImageDraw.Draw(im)
    poly: list[tuple[float, float]] = []
    cur = (0.0, 0.0)
    ts = np.linspace(0.0, 1.0, 9)[1:]

    def flush() -> None:
        nonlocal poly
        if len(poly) >= 3:
            draw.polygon(poly, fill=255)
        poly = []

    for verb, pts in sk:
        if verb == pathops.PathVerb.MOVE:
            flush()
            cur = (pts[0][0] * scale, pts[0][1] * scale)
            poly = [cur]
        elif verb == pathops.PathVerb.LINE:
            cur = (pts[0][0] * scale, pts[0][1] * scale)
            poly.append(cur)
        elif verb == pathops.PathVerb.CUBIC:
            p0 = cur
            p1 = (pts[0][0] * scale, pts[0][1] * scale)
            p2 = (pts[1][0] * scale, pts[1][1] * scale)
            p3 = (pts[2][0] * scale, pts[2][1] * scale)
            for t in ts:
                u = 1.0 - t
                x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
                y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
                poly.append((x, y))
            cur = p3
        elif verb == pathops.PathVerb.CLOSE:
            flush()
    flush()
    return np.asarray(im, dtype=np.uint8) > 127


def run_kurbo_stroke_cli(
    curve_fitter_bin: str,
    name: str,
    pts: np.ndarray,
    widths: np.ndarray,
    tmpdir: Path,
    point_types: list[str] | None = None,
    use_skeleton_refit: bool = True,
) -> tuple[str, str]:
    ptypes = point_types if point_types is not None else ["Smooth"] * len(pts)
    spec = {
        "name": name,
        "description": f"parametric stroke {name}",
        "test_type": "skeleton_preservation",
        "input": {
            "points": [
                {"x": float(p[0]), "y": float(p[1]), "point_type": ptypes[i]}
                for i, p in enumerate(pts)
            ],
            "is_closed": False,
        },
        "stroke": {"widths": [float(max(w, 2.0)) for w in widths], "tolerance": 0.25},
        "operations": (
            ["fit_curve", "stroke", "register_skeleton", "refit_stroke_with_skeleton"]
            if use_skeleton_refit
            else ["fit_curve", "stroke"]
        ),
        "outputs": {
            "fitted_curve": f"{name}_spine",
            "stroke_outline": f"{name}_stroke",
            "skeleton_corrected": f"{name}_refit",
        },
    }
    in_json = tmpdir / f"{name}.json"
    in_json.write_text(json.dumps(spec))
    subprocess.run([curve_fitter_bin, "-t", str(in_json), "-o", str(tmpdir)], capture_output=True, text=True, check=True)

    def first_path_d(svg_p: Path) -> str:
        root = ET.parse(svg_p).getroot()
        for elem in root.iter():
            if elem.tag.split("}")[-1] == "path":
                return elem.attrib.get("d", "")
        return ""

    spine_d = first_path_d(tmpdir / f"{name}_spine.svg")
    stroke_file = tmpdir / (f"{name}_refit.svg" if use_skeleton_refit else f"{name}_stroke.svg")
    return spine_d, first_path_d(stroke_file)


def build_whateverfont_skia(params: dict) -> pathops.Path:
    pen_cfg = params["pen"]
    pen = Pen.for_stems(
        vertical=float(pen_cfg["vertical"]),
        contrast=float(pen_cfg["contrast"]),
        angle=float(pen_cfg["angle_deg"]),
    )
    paths: list[pathops.Path] = []
    for st in params["strokes"]:
        pts = st["pts"]
        wls = st["wl"]
        wrs = st["wr"]
        nodes = [
            Node(complex(p[0], p[1]), wl=float(wl), wr=float(wr), smooth=True)
            for p, wl, wr in zip(pts, wls, wrs)
        ]
        stroke = Stroke(nodes, pen=pen, cap=Cap.ROUND, tension=float(st.get("tension", 0.34)))
        contours = wf_expand(stroke)
        paths.append(contours_to_skia_path(contours))
    for _, b in params.get("balls", {}).items():
        paths.append(contours_to_skia_path([ellipse_contour(*b)]))
    return skia_union_paths(paths)


def init_whateverfont_params(anatomy: dict) -> dict:
    pen_cfg = anatomy.get("pen", {"vertical": 36.0, "contrast": 0.40, "angle_deg": -28.0})
    pen = Pen.for_stems(
        vertical=float(pen_cfg["vertical"]),
        contrast=float(pen_cfg["contrast"]),
        angle=float(pen_cfg["angle_deg"]),
    )
    strokes_out = []
    for st in anatomy["strokes"]:
        pts = np.asarray(st["pts"], dtype=float)
        ws = np.asarray(st["widths"], dtype=float)
        n = len(pts)
        mults = []
        for i in range(n):
            dv = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == n - 1 else pts[i + 1] - pts[i - 1])
            length = max(math.hypot(dv[0], dv[1]), 1e-6)
            base_w = 2.0 * pen.half(complex(dv[0] / length, dv[1] / length))
            mults.append(float(np.clip(ws[i] / max(base_w, 1.0), 0.15, 2.2)))
        strokes_out.append({
            "name": st["name"],
            "pts": pts.tolist(),
            "wl": list(mults),
            "wr": list(mults),
            "tension": float(st.get("tension", 0.34)),
        })
    return {"pen": pen_cfg, "strokes": strokes_out, "balls": anatomy.get("balls", {})}


def optimize_whateverfont_widths(params: dict, ref_mask: np.ndarray, abs_sdf: np.ndarray) -> dict:
    height, width = ref_mask.shape
    ref_area = max(int(ref_mask.sum()), 1)

    def eval_loss(p_dict: dict) -> float:
        sk = build_whateverfont_skia(p_dict)
        cand = rasterize_skia_mask(sk, width, height, scale=1.0)
        xor = cand ^ ref_mask
        return float(xor.sum()) / ref_area + 0.15 * float(abs_sdf[xor].sum()) / ref_area

    best = json.loads(json.dumps(params))
    for idx, st in enumerate(best["strokes"]):
        n = len(st["pts"])
        v0 = np.array(st["wl"] + st["wr"], dtype=float)

        def obj(v: np.ndarray, i: int = idx, count: int = n) -> float:
            q = json.loads(json.dumps(best))
            q["strokes"][i]["wl"] = np.clip(v[:count], 0.12, 2.6).tolist()
            q["strokes"][i]["wr"] = np.clip(v[count:], 0.12, 2.6).tolist()
            return eval_loss(q)

        res = minimize(obj, v0, method="Powell", options={"maxiter": 2, "maxfev": 200, "ftol": 1e-4, "xtol": 0.02})
        best["strokes"][idx]["wl"] = np.clip(res.x[:n], 0.12, 2.6).tolist()
        best["strokes"][idx]["wr"] = np.clip(res.x[n:], 0.12, 2.6).tolist()
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description="Run kurbo-curve-fit-stroke and whateverfont parametric engines.")
    parser.add_argument("--workdir", type=Path, required=True, help="Experiment working directory containing ref/.")
    parser.add_argument("--anatomy-json", type=Path, required=True, help="Initial stroke/ball anatomy JSON.")
    parser.add_argument("--curve-fitter-bin", type=str, default=None, help="Path to kurbo curve_fitter binary (optional).")
    parser.add_argument("--optimize", action="store_true", help="Run Powell width optimization for whateverfont.")
    args = parser.parse_args()

    out_dir = args.workdir / "candidates/parametric"
    out_dir.mkdir(parents=True, exist_ok=True)
    _, ref_mask, sdf = load_ref_targets(args.workdir / "ref/ref_alpha.npy")
    height, width = ref_mask.shape
    abs_sdf = np.abs(sdf)

    anatomy = json.loads(args.anatomy_json.read_text())

    if args.curve_fitter_bin:
        with tempfile.TemporaryDirectory(prefix="kurbo_bench_") as td:
            paths = []
            for st in anatomy["strokes"]:
                _, stroke_d = run_kurbo_stroke_cli(
                    args.curve_fitter_bin,
                    st["name"],
                    np.asarray(st["pts"], dtype=float),
                    np.asarray(st["widths"], dtype=float),
                    Path(td),
                    point_types=st.get("point_types"),
                )
                paths.append(svg_d_to_skia_path(stroke_d))
            sk_strokes = skia_union_paths(paths)
            write_svg_from_skia(sk_strokes, out_dir / "param_kurbo_strokes.svg", width, height)
            if anatomy.get("balls"):
                ball_paths = [contours_to_skia_path([ellipse_contour(*b)]) for b in anatomy["balls"].values()]
                sk_balls = skia_union_paths(paths + ball_paths)
                write_svg_from_skia(sk_balls, out_dir / "param_kurbo_plus_balls.svg", width, height)

    wf_params = init_whateverfont_params(anatomy)
    if args.optimize:
        wf_params = optimize_whateverfont_widths(wf_params, ref_mask, abs_sdf)
    sk_wf = build_whateverfont_skia(wf_params)
    write_svg_from_skia(sk_wf, out_dir / "param_whateverfont_asym.svg", width, height)
    (out_dir / "param_whateverfont_asym.spec.json").write_text(json.dumps(wf_params, indent=2) + "\n")
    print(f"Wrote parametric outputs to {out_dir}")


if __name__ == "__main__":
    main()
