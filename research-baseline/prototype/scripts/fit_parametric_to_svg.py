#!/usr/bin/env python3
"""Fit an editable parametric LigatureSpec (Hobby G2 spines + elliptical Pen + C2 CubicSpline
asymmetric wl/wr + integrated G1 tangent-blended teardrop terminals) against a reference SVG outline.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pathops
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize

from dens_ligature.evaluate import compare_alphas, curvature_discipline, render_svg_alpha
from dens_ligature.geometry import CalligraphicPen
from dens_ligature.model import LigatureSpec, build_ligature_paths, render_debug_svg, render_svg


def rasterize_skia_fast(sk: pathops.Path, width: int, height: int, scale: float = 1.0) -> np.ndarray:
    sw, sh = int(round(width * scale)), int(round(height * scale))
    acc = np.zeros((sh, sw), dtype=np.uint8)
    mask_im = Image.new("L", (sw, sh), 0)
    mdraw = ImageDraw.Draw(mask_im)
    cur: list[tuple[float, float]] = []
    last = (0.0, 0.0)

    def flush() -> None:
        nonlocal acc
        if len(cur) >= 3:
            mask_im.paste(0, (0, 0, sw, sh))
            mdraw.polygon(cur, fill=1)
            acc ^= np.asarray(mask_im, dtype=np.uint8)
        cur.clear()

    ts = np.linspace(0.0, 1.0, 10)[1:]
    u = 1.0 - ts
    b0, b1, b2, b3 = u**3, 3 * u**2 * ts, 3 * u * ts**2, ts**3
    q0, q1, q2 = u**2, 2 * u * ts, ts**2

    for verb, pts in sk:
        if verb == pathops.PathVerb.MOVE:
            flush()
            last = (pts[0][0] * scale, pts[0][1] * scale)
            cur.append(last)
        elif verb == pathops.PathVerb.LINE:
            last = (pts[0][0] * scale, pts[0][1] * scale)
            cur.append(last)
        elif verb == pathops.PathVerb.QUAD:
            p0x, p0y = last
            p1x, p1y = pts[0][0] * scale, pts[0][1] * scale
            p2x, p2y = pts[1][0] * scale, pts[1][1] * scale
            cur.extend(zip((q0 * p0x + q1 * p1x + q2 * p2x).tolist(), (q0 * p0y + q1 * p1y + q2 * p2y).tolist()))
            last = (p2x, p2y)
        elif verb == pathops.PathVerb.CUBIC:
            p0x, p0y = last
            p1x, p1y = pts[0][0] * scale, pts[0][1] * scale
            p2x, p2y = pts[1][0] * scale, pts[1][1] * scale
            p3x, p3y = pts[2][0] * scale, pts[2][1] * scale
            cur.extend(
                zip((b0 * p0x + b1 * p1x + b2 * p2x + b3 * p3x).tolist(), (b0 * p0y + b1 * p1y + b2 * p2y + b3 * p3y).tolist())
            )
            last = (p3x, p3y)
        elif verb == pathops.PathVerb.CLOSE:
            flush()
    flush()
    return acc.astype(bool)


def clone_spec(spec: LigatureSpec) -> LigatureSpec:
    return LigatureSpec.from_dict(spec.to_dict())


def sync_joins(spec: LigatureSpec) -> None:
    for st in spec.strokes:
        for k in st.knots:
            if k.join is not None and k.join in spec.joins:
                k.x, k.y = spec.joins[k.join]


def width_smoothness_penalty(spec: LigatureSpec, weight: float = 0.0025) -> float:
    """Gentle second-difference regularizer on wl/wr to preserve calligraphic smoothness."""
    pen = 0.0
    for st in spec.strokes:
        wl = np.array([k.wl for k in st.knots])
        wr = np.array([k.wr for k in st.knots])
        if len(wl) >= 3:
            pen += float(np.sum(np.diff(wl, 2) ** 2) + np.sum(np.diff(wr, 2) ** 2))
    return weight * pen


def loss_fn(spec: LigatureSpec, ref_mask: np.ndarray, abs_sdf: np.ndarray, scale: float) -> float:
    try:
        sk, _ = build_ligature_paths(spec, fit_tol=0.18 if scale < 1.0 else 0.10)
        cand = rasterize_skia_fast(sk, spec.width, spec.height, scale=scale)
        xor = cand ^ ref_mask
        area_err = float(xor.sum()) / float(ref_mask.sum())
        dist_err = float(abs_sdf[xor].sum()) / float(ref_mask.sum())
        return area_err + 0.25 * dist_err + width_smoothness_penalty(spec)
    except Exception:
        return 10.0


def downsample_target(mask: np.ndarray, width: int, height: int, scale: float) -> tuple[np.ndarray, np.ndarray]:
    if scale >= 0.999:
        return mask, distance_transform_edt(~mask) + distance_transform_edt(mask)
    sw, sh = int(round(width * scale)), int(round(height * scale))
    m_img = Image.fromarray((mask.astype(np.uint8) * 255)).resize((sw, sh), Image.Resampling.BILINEAR)
    m_s = np.asarray(m_img) >= 128
    return m_s, distance_transform_edt(~m_s) + distance_transform_edt(m_s)


def optimize_terminal(spec: LigatureSpec, st_idx: int, is_end: bool, m, d, sc: float, maxfev: int = 260) -> LigatureSpec:
    cap = spec.strokes[st_idx].end_cap if is_end else spec.strokes[st_idx].start_cap
    if cap.kind != "teardrop":
        return spec
    v0 = np.array(
        [cap.cx, cap.cy, cap.rx, cap.ry, cap.angle_deg, cap.neck_t_l, cap.neck_t_r, cap.bulb_t_l, cap.bulb_t_r],
        dtype=float,
    )
    base_cx, base_cy = cap.cx, cap.cy

    def apply(v):
        q = clone_spec(spec)
        c = q.strokes[st_idx].end_cap if is_end else q.strokes[st_idx].start_cap
        c.cx = float(np.clip(v[0], base_cx - 16.0, base_cx + 16.0))
        c.cy = float(np.clip(v[1], base_cy - 16.0, base_cy + 16.0))
        c.rx = float(np.clip(v[2], 10.0, 50.0))
        c.ry = float(np.clip(v[3], 10.0, 55.0))
        c.angle_deg = float(v[4])
        c.neck_t_l = float(np.clip(v[5], 0.15, 0.78))
        c.neck_t_r = float(np.clip(v[6], 0.15, 0.78))
        c.bulb_t_l = float(np.clip(v[7], 0.15, 0.78))
        c.bulb_t_r = float(np.clip(v[8], 0.15, 0.78))
        return q

    res = minimize(
        lambda v: loss_fn(apply(v), m, d, sc),
        v0,
        method="Powell",
        options={"maxiter": 3, "maxfev": maxfev, "ftol": 3e-5, "xtol": 0.12},
    )
    return apply(res.x)


def optimize_stroke_widths(spec: LigatureSpec, st_idx: int, m, d, sc: float, maxfev: int = 360) -> LigatureSpec:
    st = spec.strokes[st_idx]
    n = len(st.knots)
    v0 = np.array([k.wl for k in st.knots] + [k.wr for k in st.knots], dtype=float)

    def apply(v):
        q = clone_spec(spec)
        for i, k in enumerate(q.strokes[st_idx].knots):
            k.wl = float(np.clip(v[i], 0.15, 2.4))
            k.wr = float(np.clip(v[n + i], 0.15, 2.4))
        return q

    res = minimize(
        lambda v: loss_fn(apply(v), m, d, sc),
        v0,
        method="Powell",
        options={"maxiter": 3, "maxfev": maxfev, "ftol": 3e-5, "xtol": 0.012},
    )
    return apply(res.x)


def optimize_stroke_knots(spec: LigatureSpec, st_idx: int, m, d, sc: float, bound: float = 10.0, maxfev: int = 400) -> LigatureSpec:
    st = spec.strokes[st_idx]
    pts0 = np.array([[k.x, k.y] for k in st.knots], dtype=float)

    def apply(v):
        q = clone_spec(spec)
        arr = np.clip(v.reshape(-1, 2), pts0 - bound, pts0 + bound)
        for i, k in enumerate(q.strokes[st_idx].knots):
            k.x, k.y = float(arr[i, 0]), float(arr[i, 1])
            if k.join is not None and k.join in q.joins:
                q.joins[k.join] = (k.x, k.y)
        sync_joins(q)
        return q

    res = minimize(
        lambda v: loss_fn(apply(v), m, d, sc),
        pts0.ravel(),
        method="Powell",
        options={"maxiter": 3, "maxfev": maxfev, "ftol": 3e-5, "xtol": 0.15},
    )
    return apply(res.x)


def optimize_pen(spec: LigatureSpec, m, d, sc: float, maxfev: int = 120) -> LigatureSpec:
    v0 = np.array([spec.pen.vertical, spec.pen.contrast, spec.pen.angle_deg], dtype=float)

    def apply(v):
        q = clone_spec(spec)
        q.pen = CalligraphicPen(
            vertical=float(np.clip(v[0], 16.0, 72.0)),
            contrast=float(np.clip(v[1], 0.20, 0.85)),
            angle_deg=float(np.clip(v[2], -65.0, 65.0)),
        )
        return q

    res = minimize(
        lambda v: loss_fn(apply(v), m, d, sc),
        v0,
        method="Powell",
        options={"maxiter": 3, "maxfev": maxfev, "ftol": 3e-5, "xtol": 0.12},
    )
    return apply(res.x)


def fit_spec_to_svg(spec: LigatureSpec, ref_svg: Path) -> tuple[LigatureSpec, dict]:
    ref_alpha = render_svg_alpha(ref_svg, spec.width, spec.height)
    ref_mask = ref_alpha >= 0.5
    m05, d05 = downsample_target(ref_mask, spec.width, spec.height, 0.5)
    m10, d10 = downsample_target(ref_mask, spec.width, spec.height, 1.0)

    print(f"[init] loss@0.5x={loss_fn(spec, m05, d05, 0.5):.5f} loss@1.0x={loss_fn(spec, m10, d10, 1.0):.5f}", flush=True)

    # Pass 1 (0.5x): pen -> widths -> knots -> teardrop terminals
    spec = optimize_pen(spec, m05, d05, 0.5)
    for idx in range(len(spec.strokes)):
        spec = optimize_stroke_widths(spec, idx, m05, d05, 0.5)
    for idx in range(len(spec.strokes)):
        spec = optimize_stroke_knots(spec, idx, m05, d05, 0.5, bound=12.0)
    for idx in range(len(spec.strokes)):
        spec = optimize_terminal(spec, idx, False, m05, d05, 0.5)
        spec = optimize_terminal(spec, idx, True, m05, d05, 0.5)
    print(f"[P1] loss@0.5x={loss_fn(spec, m05, d05, 0.5):.5f} pen={spec.pen}", flush=True)

    # Pass 2 (1.0x full resolution): widths -> knots -> teardrop terminals -> widths polish
    for idx in range(len(spec.strokes)):
        spec = optimize_stroke_widths(spec, idx, m10, d10, 1.0, maxfev=320)
    for idx in range(len(spec.strokes)):
        spec = optimize_stroke_knots(spec, idx, m10, d10, 1.0, bound=6.0, maxfev=340)
    for idx in range(len(spec.strokes)):
        spec = optimize_terminal(spec, idx, False, m10, d10, 1.0, maxfev=220)
        spec = optimize_terminal(spec, idx, True, m10, d10, 1.0, maxfev=220)
    for idx in range(len(spec.strokes)):
        spec = optimize_stroke_widths(spec, idx, m10, d10, 1.0, maxfev=200)

    svg_text = render_svg(spec, fit_tol=0.08)
    cand_alpha = render_svg_alpha(svg_text, spec.width, spec.height)
    report = {
        "pen": {"vertical": spec.pen.vertical, "contrast": spec.pen.contrast, "angle_deg": spec.pen.angle_deg},
        "vs_reference_svg": compare_alphas(ref_alpha, cand_alpha),
        "generated_curve_discipline": curvature_discipline(svg_text),
        "reference_curve_discipline": curvature_discipline(ref_svg.read_text()),
    }
    return spec, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit a parametric LigatureSpec against a target SVG outline.")
    parser.add_argument("--init-spec", type=Path, required=True, help="Initial editable LigatureSpec JSON.")
    parser.add_argument("--ref-svg", type=Path, required=True, help="Reference SVG outline (same canvas dimensions).")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for fitted spec, SVGs, and metrics.")
    args = parser.parse_args()

    spec = LigatureSpec.load(args.init_spec)
    fitted, report = fit_spec_to_svg(spec, args.ref_svg)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    fitted.save(args.out_dir / f"{fitted.name}_fitted.json")
    (args.out_dir / f"{fitted.name}_fitted.svg").write_text(render_svg(fitted, fit_tol=0.08))
    (args.out_dir / f"{fitted.name}_fitted_spines.svg").write_text(render_debug_svg(fitted, fit_tol=0.08))
    (args.out_dir / f"{fitted.name}_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
