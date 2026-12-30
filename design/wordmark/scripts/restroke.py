#!/usr/bin/env python3
"""Reusable single-trajectory calligraphic re-stroking and verification on top of Deplume.

Uses Deplume's exact Hobby G2 spline solver (`solve_hobby_spline`), pen models
(`eval_pen_half_widths`), continuous C2 width expansion (`expand_stroke`), and
integrated terminals (`TerminalSpec`) without reimplementing the drawing engine.

A design is represented as ONE continuous open `StrokeSpec` (`closed=False`) inside
a standard `deplume.v1` `DeplumeDocument`, including all letters (`d-e-n-s`),
flourishes, canopy sweeps, and self-crossings.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Sequence

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from shapely.geometry import LineString

from deplume.geometry import CubicSeg, eval_pen_half_widths, solve_hobby_spline, wrap_pi
from deplume.schema import (
    CanvasSpec,
    DeplumeDocument,
    KnotSpec,
    PenSpec,
    StrokeSpec,
    TerminalSpec,
    WidthSample,
)
from deplume.stroke import ExpandedStroke, cubics_to_svg_d, expand_stroke


@dataclass
class DuctusKnot:
    """Editable waypoint on a single continuous open `dens` trajectory."""

    x: float
    y: float
    phase: str
    pressure: float = 0.50
    width_mult: float = 1.0
    asym_bias: float = 0.0
    point_type: Literal["smooth", "corner", "line"] = "smooth"
    in_angle_deg: float | None = None
    out_angle_deg: float | None = None
    tension_in: float = 1.0
    tension_out: float = 1.0
    tag: str = ""  # e.g. "d_to_e", "canopy_crest", "e_to_n", "n_to_s"


@dataclass
class HistoricalTransferParams:
    """Construction parameters transported from Deplume-recovered historical strokes."""

    name: str
    source_strokes: list[str]
    pen: PenSpec
    base_scale: float = 1.0
    min_hairline_px: float = 2.4
    max_shade_px: float = 19.0
    asym_base: float = 0.0
    asym_kappa_gain: float = 0.06
    inner_radius_guard: float = 0.64  # strictly below Deplume's 0.88 hard cusp clamp
    start_terminal: TerminalSpec = field(default_factory=lambda: TerminalSpec(kind="taper", tip_radius=0.55, taper_fraction=0.035))
    end_terminal: TerminalSpec = field(default_factory=lambda: TerminalSpec(kind="taper", tip_radius=0.55, taper_fraction=0.035))
    width_profile_samples: int = 96
    description: str = ""


@dataclass
class DuctusSpec:
    """Complete specification of one continuous open wordmark trajectory."""

    id: str
    title: str
    subtitle: str
    canvas_width: float
    canvas_height: float
    knots: list[DuctusKnot]
    style: HistoricalTransferParams
    auto_end_teardrop: dict[str, float] | None = None
    auto_start_teardrop: dict[str, float] | None = None


def _compute_auto_teardrop(
    spine_segs: Sequence[CubicSeg],
    end: Literal["start", "end"],
    rx: float,
    ry: float,
    offset_along: float,
    offset_left: float,
    angle_offset_deg: float = 0.0,
    neck_t: float = 0.42,
    bulb_t: float = 0.42,
) -> TerminalSpec:
    """Position an integrated Deplume G1 teardrop bulb smoothly relative to spine endpoint."""
    if end == "end":
        seg = spine_segs[-1]
        p = seg.p3
        t_out = seg.unit_tangent(1.0)
    else:
        seg = spine_segs[0]
        p = seg.p0
        t_out = -seg.unit_tangent(0.0)
    n_left = 1j * t_out
    center = p + t_out * offset_along + n_left * offset_left
    ang_deg = math.degrees(math.atan2(t_out.imag, t_out.real)) + angle_offset_deg
    return TerminalSpec(
        kind="teardrop",
        cx=round(float(center.real), 3),
        cy=round(float(center.imag), 3),
        rx=rx,
        ry=ry,
        angle_deg=round(ang_deg, 2),
        neck_t_l=neck_t,
        neck_t_r=neck_t,
        bulb_t_l=bulb_t,
        bulb_t_r=bulb_t,
    )


def restroke_ductus(ductus: DuctusSpec) -> DeplumeDocument:
    """Transport recovered historical pen & width parameters onto a single open ductus.

    Produces a valid, editable `deplume.v1` `DeplumeDocument` with exactly ONE open
    `StrokeSpec` (`closed=False`) whose geometry and continuous C2 width profile are
    directly expanded by Deplume's own Hobby spline and stroke expansion engine.
    """
    style = ductus.style
    knots_spec = [
        KnotSpec(
            x=round(k.x, 3),
            y=round(k.y, 3),
            pressure=round(k.pressure, 4),
            point_type=k.point_type,
            in_angle_deg=k.in_angle_deg,
            out_angle_deg=k.out_angle_deg,
            tension_in=k.tension_in,
            tension_out=k.tension_out,
        )
        for k in ductus.knots
    ]

    # Solve exact Hobby G2 spine via Deplume
    spine_segs = solve_hobby_spline(knots_spec, closed=False)
    if not spine_segs:
        raise ValueError(f"Empty Hobby spine for ductus {ductus.id}")

    seg_lens = [max(s.length(), 1e-6) for s in spine_segs]
    knot_s = np.concatenate([[0.0], np.cumsum(seg_lens)])
    tot_len = float(knot_s[-1])
    knot_u = knot_s / max(tot_len, 1e-9)

    # Dense sampling along the exact Hobby spine
    samples_per_seg = 37
    c_list, T_list, k_list, s_list = [], [], [], []
    for idx, seg in enumerate(spine_segs):
        ts = np.linspace(0.0, 1.0, samples_per_seg)
        c_pts = seg.points_vec(ts)
        c_d1 = seg.deriv_vec(ts)
        sp = np.maximum(np.abs(c_d1), 1e-9)
        T = c_d1 / sp
        if abs(c_d1[0]) < 1e-7:
            T[0] = seg.unit_tangent(0.0)
        if abs(c_d1[-1]) < 1e-7:
            T[-1] = seg.unit_tangent(1.0)
        kappa = seg.curvature_vec(ts)
        seg_ds = np.abs(np.diff(c_pts))
        local_s = np.concatenate([[0.0], np.cumsum(seg_ds)])
        s_glob = knot_s[idx] + local_s * (seg_lens[idx] / max(float(local_s[-1]), 1e-9))
        if idx > 0:
            c_pts, T, kappa, s_glob = c_pts[1:], T[1:], kappa[1:], s_glob[1:]
        c_list.append(c_pts)
        T_list.append(T)
        k_list.append(kappa)
        s_list.append(s_glob)

    T_all = np.concatenate(T_list)
    kappa_all = np.concatenate(k_list)
    s_all = np.concatenate(s_list)
    u_all = np.clip(s_all / max(float(s_all[-1]), 1e-9), 0.0, 1.0)

    # Smooth monotone PCHIP interpolation of semantic pressure, width multiplier & asymmetry
    # (PCHIP prevents CubicSpline ringing/overshoot between knots!)
    p_knots = np.array([k.pressure for k in ductus.knots], dtype=np.float64)
    m_knots = np.array([k.width_mult for k in ductus.knots], dtype=np.float64)
    a_knots = np.array([k.asym_bias for k in ductus.knots], dtype=np.float64)
    p_eval = np.clip(PchipInterpolator(knot_u, p_knots)(u_all), 0.0, 2.0)
    m_eval = np.clip(PchipInterpolator(knot_u, m_knots)(u_all), 0.15, 3.0)
    a_eval = np.clip(PchipInterpolator(knot_u, a_knots)(u_all), -0.35, 0.35)

    # Evaluate Deplume's own calligraphic pen model along the continuous spine
    hl_pen, hr_pen = eval_pen_half_widths(style.pen, T_all, p_eval, width_scale=style.base_scale)
    full_w = np.clip((hl_pen + hr_pen) * m_eval, style.min_hairline_px, style.max_shade_px)

    # Transport recovered opposed-boundary asymmetry: baseline + gentle curvature-coupled bias
    # Normalized curvature response tanh(kappa * 35) keeps asymmetry smooth and bounded.
    asym_total = np.clip(style.asym_base + a_eval + style.asym_kappa_gain * np.tanh(kappa_all * 35.0), -0.32, 0.32)
    hl = full_w * (0.5 + asym_total)
    hr = full_w * (0.5 - asym_total)

    # Smooth curvature-aware inner-radius guard (strictly below Deplume's 0.88 hard clamp)
    # Prevents inner offset cusps, bowties, and sharp clamping kinks on tight bends.
    guard = style.inner_radius_guard
    max_in_l = np.where(kappa_all > 1e-4, guard / np.maximum(kappa_all, 1e-4), 1e6)
    max_in_r = np.where(kappa_all < -1e-4, guard / np.maximum(-kappa_all, 1e-4), 1e6)
    hl = np.minimum(hl, max_in_l)
    hr = np.minimum(hr, max_in_r)

    # Gentle Gaussian smoothing in arc-length domain so the sampled C2 width_profile is silky smooth
    if len(hl) >= 15:
        sigma = 3.0
        rad = 9
        gx = np.arange(-rad, rad + 1, dtype=np.float64)
        kern = np.exp(-0.5 * (gx / sigma) ** 2)
        kern /= kern.sum()
        hl_s = np.convolve(np.pad(hl, rad, mode="edge"), kern, mode="valid")
        hr_s = np.convolve(np.pad(hr, rad, mode="edge"), kern, mode="valid")
        # Re-enforce inner-radius guard strictly after smoothing
        hl = np.minimum(np.maximum(hl_s, 0.45 * style.min_hairline_px), max_in_l)
        hr = np.minimum(np.maximum(hr_s, 0.45 * style.min_hairline_px), max_in_r)

    # Sample compact C2 width_profile at uniform arc-length grid + exact knot positions
    u_grid = np.linspace(0.0, 1.0, style.width_profile_samples)
    # Also ensure every knot's u is well-represented without collapsing adjacent nodes
    u_merged = [0.0]
    candidates_u = sorted(set(u_grid.tolist() + [round(float(x), 5) for x in knot_u]))
    min_du = 0.0045
    for ui in candidates_u:
        if ui - u_merged[-1] >= min_du and (1.0 - ui) >= min_du:
            u_merged.append(ui)
    u_merged.append(1.0)
    u_arr = np.asarray(u_merged, dtype=np.float64)
    wl_samp = np.interp(u_arr, u_all, hl)
    wr_samp = np.interp(u_arr, u_all, hr)
    width_profile = [
        WidthSample(u=round(float(ui), 5), wl=round(float(wli), 4), wr=round(float(wri), 4))
        for ui, wli, wri in zip(u_arr, wl_samp, wr_samp)
    ]

    # Configure terminals (including optional spine-aligned G1 teardrop)
    start_term = style.start_terminal.model_copy(deep=True)
    end_term = style.end_terminal.model_copy(deep=True)
    if ductus.auto_start_teardrop is not None:
        cfg = ductus.auto_start_teardrop
        start_term = _compute_auto_teardrop(
            spine_segs,
            "start",
            rx=cfg["rx"],
            ry=cfg["ry"],
            offset_along=cfg.get("offset_along", cfg["rx"] * 0.9),
            offset_left=cfg.get("offset_left", 0.0),
            angle_offset_deg=cfg.get("angle_offset_deg", 0.0),
            neck_t=cfg.get("neck_t", 0.42),
            bulb_t=cfg.get("bulb_t", 0.42),
        )
    if ductus.auto_end_teardrop is not None:
        cfg = ductus.auto_end_teardrop
        end_term = _compute_auto_teardrop(
            spine_segs,
            "end",
            rx=cfg["rx"],
            ry=cfg["ry"],
            offset_along=cfg.get("offset_along", cfg["rx"] * 0.9),
            offset_left=cfg.get("offset_left", 0.0),
            angle_offset_deg=cfg.get("angle_offset_deg", 0.0),
            neck_t=cfg.get("neck_t", 0.42),
            bulb_t=cfg.get("bulb_t", 0.42),
        )

    knot_phases = [
        {
            "knot_index": idx,
            "phase": k.phase,
            "tag": k.tag,
            "u": round(float(knot_u[idx]), 5),
            "point_type": k.point_type,
        }
        for idx, k in enumerate(ductus.knots)
    ]

    stroke = StrokeSpec(
        id=f"{ductus.id}_trajectory",
        group="wordmark",
        pen_id=style.pen.id,
        knots=knots_spec,
        closed=False,
        width_profile=width_profile,
        start_terminal=start_term,
        end_terminal=end_term,
        width_scale=1.0,
        metadata={
            "single_continuous_open_trajectory": True,
            "style_name": style.name,
            "historical_source_strokes": style.source_strokes,
            "knot_phases": knot_phases,
        },
    )

    doc = DeplumeDocument(
        name=ductus.id,
        description=f"{ductus.title} — {ductus.subtitle}",
        canvas=CanvasSpec(
            width=ductus.canvas_width,
            height=ductus.canvas_height,
            background="#fdfdfc",
            ink_color="#141414",
        ),
        pens=[style.pen.model_copy(deep=True)],
        strokes=[stroke],
        metadata={
            "deplume_pin": "e6c7b2d1175871f46fc722e23036122ee1c69304",
            "title": ductus.title,
            "subtitle": ductus.subtitle,
            "style_name": style.name,
            "style_description": style.description,
            "historical_source_strokes": style.source_strokes,
            "fill_rule_note": (
                "Single self-crossing open StrokeSpec requires SVG fill-rule='nonzero' so "
                "self-crossings remain solid ink rather than punching even-odd holes."
            ),
        },
    )
    return doc


def render_clean_wordmark_svg(
    doc: DeplumeDocument,
    *,
    background: str | None = "#fdfdfc",
    ink_color: str = "#141414",
    fit_tol: float = 0.12,
    samples_per_seg: int = 33,
    padding: float | None = None,
) -> tuple[str, ExpandedStroke]:
    """Generate clean standalone SVG directly from Deplume's `expand_stroke` using `fill-rule="nonzero"`.

    Note: Deplume's `document_to_svg` currently hardcodes `fill-rule="evenodd"`, which
    punches white holes where a single open `StrokeSpec` crosses itself. Here we serialize
    Deplume's exact `expand_stroke` cubic contours with `fill-rule="nonzero"` (and propose
    a `fill_rule` parameter for Deplume separately).
    """
    assert len(doc.strokes) == 1, f"Expected 1 stroke, got {len(doc.strokes)}"
    st = doc.strokes[0]
    assert not st.closed, "Wordmark trajectory must be open (closed=False)"
    pen = doc.pen_map().get(st.pen_id, doc.pen_map()["default"])
    exp = expand_stroke(st, pen, fit_tol=fit_tol, samples_per_seg=samples_per_seg)
    d = cubics_to_svg_d(exp.contours, closed=True)

    if padding is not None:
        # Tight viewBox around actual expanded ink contour
        pts = []
        for c in exp.contours:
            for seg in c:
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    p = seg.point(t)
                    pts.append((p.real, p.imag))
        arr = np.asarray(pts, dtype=np.float64)
        xmin, ymin = float(arr[:, 0].min()) - padding, float(arr[:, 1].min()) - padding
        xmax, ymax = float(arr[:, 0].max()) + padding, float(arr[:, 1].max()) + padding
        vb_w, vb_h = xmax - xmin, ymax - ymin
        viewbox = f"{xmin:.2f} {ymin:.2f} {vb_w:.2f} {vb_h:.2f}"
        w_attr, h_attr = vb_w, vb_h
    else:
        w_attr, h_attr = doc.canvas.width, doc.canvas.height
        viewbox = f"0 0 {w_attr:.2f} {h_attr:.2f}"

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_attr:.0f}" height="{h_attr:.0f}" viewBox="{viewbox}">',
    ]
    if background and background.lower() != "none":
        if padding is not None:
            lines.append(f'  <rect x="{xmin:.2f}" y="{ymin:.2f}" width="{vb_w:.2f}" height="{vb_h:.2f}" fill="{background}"/>')
        else:
            lines.append(f'  <rect width="100%" height="100%" fill="{background}"/>')
    lines.append(
        f'  <path id="{exp.stroke_id}" data-group="{exp.group}" d="{d}" fill="{ink_color}" fill-rule="nonzero"/>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n", exp


def verify_single_stroke(
    doc: DeplumeDocument,
    *,
    fit_tol: float = 0.12,
    samples_per_seg: int = 33,
) -> dict[str, Any]:
    """Numerically verify spine continuity, width smoothness, self-crossings, and expanded outline quality."""
    assert len(doc.strokes) == 1, "Document must contain exactly ONE StrokeSpec"
    st = doc.strokes[0]
    assert not st.closed, "StrokeSpec must be an open trajectory (closed=False)"
    assert len(doc.rules) == 0, "No auxiliary procedural rules allowed alongside the single stroke"

    pen = doc.pen_map().get(st.pen_id, doc.pen_map()["default"])
    exp = expand_stroke(st, pen, fit_tol=fit_tol, samples_per_seg=samples_per_seg)
    segs = exp.spine_segs
    knot_meta = {km["knot_index"]: km for km in st.metadata.get("knot_phases", [])}

    # 1. Spine continuity at every interior knot (position, tangent angle, curvature)
    smooth_pos_jumps: list[float] = []
    smooth_tan_jumps_deg: list[float] = []
    smooth_kappa_jumps: list[float] = []
    tagged_transitions: list[dict[str, Any]] = []
    corner_knots: list[dict[str, Any]] = []

    for i in range(1, len(segs)):
        s_prev = segs[i - 1]
        s_next = segs[i]
        k = st.knots[i]
        pos_jump = abs(s_next.p0 - s_prev.p3)
        t_in = s_prev.unit_tangent(1.0)
        t_out = s_next.unit_tangent(0.0)
        tan_jump_deg = abs(math.degrees(wrap_pi(math.atan2(t_out.imag, t_out.real) - math.atan2(t_in.imag, t_in.real))))
        k_in = float(s_prev.curvature_vec(np.array([1.0]))[0])
        k_out = float(s_next.curvature_vec(np.array([0.0]))[0])
        k_jump = abs(k_out - k_in)

        km = knot_meta.get(i, {})
        rec = {
            "knot_index": i,
            "phase": km.get("phase", ""),
            "tag": km.get("tag", ""),
            "u": km.get("u", 0.0),
            "point_type": k.point_type,
            "pos_jump_px": round(float(pos_jump), 6),
            "tangent_jump_deg": round(float(tan_jump_deg), 5),
            "kappa_in": round(k_in, 6),
            "kappa_out": round(k_out, 6),
            "kappa_jump": round(float(k_jump), 6),
        }
        if k.point_type == "smooth" and k.in_angle_deg is None and k.out_angle_deg is None:
            smooth_pos_jumps.append(float(pos_jump))
            smooth_tan_jumps_deg.append(float(tan_jump_deg))
            smooth_kappa_jumps.append(float(k_jump))
        elif k.point_type == "smooth":
            # Smooth knot with explicit tangent angle: still G1 tangent continuous
            smooth_pos_jumps.append(float(pos_jump))
            smooth_tan_jumps_deg.append(float(tan_jump_deg))
        else:
            corner_knots.append(rec)

        if km.get("tag"):
            tagged_transitions.append(rec)

    # 2. Width continuity & inner-offset curvature ratio (bowtie/pinch check!)
    s = exp.arc_s
    L = float(s[-1])
    hl = exp.half_widths_l
    hr = exp.half_widths_r
    w_tot = hl + hr
    dw_ds = np.gradient(w_tot, s)

    # Exact curvature along sampled spine
    k_list = []
    for idx, seg in enumerate(segs):
        ts = np.linspace(0.0, 1.0, samples_per_seg)
        kv = seg.curvature_vec(ts)
        if idx > 0:
            kv = kv[1:]
        k_list.append(kv)
    kappa_all = np.concatenate(k_list)
    inner_ratio_l = np.where(kappa_all > 1e-4, hl * kappa_all, 0.0)
    inner_ratio_r = np.where(kappa_all < -1e-4, hr * (-kappa_all), 0.0)
    max_inner_ratio = float(max(np.max(inner_ratio_l), np.max(inner_ratio_r)))
    clamped_count = int(np.sum((inner_ratio_l >= 0.85) | (inner_ratio_r >= 0.85)))

    # 3. Spine self-crossings (detect every legitimate self-intersection & crossing angle)
    pts_xy = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])
    # Downsample slightly for fast exact segment-segment crossing detection
    step = max(1, len(pts_xy) // 360)
    sp_sub = pts_xy[::step]
    u_sub = (s[::step]) / max(L, 1e-9)
    w_sub = w_tot[::step]
    crossings: list[dict[str, Any]] = []
    min_sep = 12  # ignore adjacent samples along the same arc
    n_sub = len(sp_sub)
    for i in range(n_sub - 1):
        a0, a1 = sp_sub[i], sp_sub[i + 1]
        seg_a = LineString([a0, a1])
        va = a1 - a0
        na = float(np.hypot(va[0], va[1]))
        if na < 1e-6:
            continue
        for j in range(i + min_sep, n_sub - 1):
            b0, b1 = sp_sub[j], sp_sub[j + 1]
            # Quick bbox reject
            if max(a0[0], a1[0]) < min(b0[0], b1[0]) or min(a0[0], a1[0]) > max(b0[0], b1[0]):
                continue
            if max(a0[1], a1[1]) < min(b0[1], b1[1]) or min(a0[1], a1[1]) > max(b0[1], b1[1]):
                continue
            seg_b = LineString([b0, b1])
            if seg_a.intersects(seg_b):
                inter = seg_a.intersection(seg_b)
                if inter.geom_type == "Point":
                    vb = b1 - b0
                    nb = float(np.hypot(vb[0], vb[1]))
                    cos_ang = abs(float(np.dot(va, vb) / max(na * nb, 1e-9)))
                    ang_deg = math.degrees(math.acos(min(1.0, cos_ang)))
                    # Deduplicate nearby hits
                    if not any(math.hypot(inter.x - c["x"], inter.y - c["y"]) < 8.0 for c in crossings):
                        crossings.append(
                            {
                                "x": round(float(inter.x), 2),
                                "y": round(float(inter.y), 2),
                                "u1": round(float(u_sub[i]), 4),
                                "u2": round(float(u_sub[j]), 4),
                                "w1_px": round(float(w_sub[i]), 2),
                                "w2_px": round(float(w_sub[j]), 2),
                                "crossing_angle_deg": round(ang_deg, 1),
                            }
                        )

    # 4. Expanded outline boundary smoothness (check left & right contour segments for kinks/pinches)
    contour = exp.contours[0]
    boundary_kinks: list[dict[str, Any]] = []
    # Find where left/right boundaries are vs terminal caps
    # Check all segment joins along the closed outline; terminal tips and sharp corners are expected
    for idx in range(len(contour)):
        s1 = contour[idx]
        s2 = contour[(idx + 1) % len(contour)]
        gap = abs(s2.p0 - s1.p3)
        t1 = s1.unit_tangent(1.0)
        t2 = s2.unit_tangent(0.0)
        ang = abs(math.degrees(wrap_pi(math.atan2(t2.imag, t2.real) - math.atan2(t1.imag, t1.real))))
        # Flag any unexpected join > 15 deg that is not right at the stroke start/end tip
        d_start = abs(s1.p3 - exp.spine_pts[0])
        d_end = abs(s1.p3 - exp.spine_pts[-1])
        near_tip = (d_start < max(w_tot[0] * 3.5, 22.0)) or (d_end < max(w_tot[-1] * 3.5, 22.0))
        near_corner = any(
            abs(s1.p3 - complex(st.knots[ck["knot_index"]].x, st.knots[ck["knot_index"]].y)) < 18.0
            for ck in corner_knots
        )
        if (gap > 0.05) or (ang > 12.0 and not near_tip and not near_corner):
            boundary_kinks.append(
                {
                    "seg_index": idx,
                    "x": round(float(s1.p3.real), 2),
                    "y": round(float(s1.p3.imag), 2),
                    "gap_px": round(float(gap), 4),
                    "turn_deg": round(float(ang), 2),
                }
            )

    # 5. Ink bbox & aspect ratio & negative space check
    c_pts = np.array([[seg.point(t).real, seg.point(t).imag] for seg in contour for t in (0.0, 0.5)])
    xmin, ymin = float(c_pts[:, 0].min()), float(c_pts[:, 1].min())
    xmax, ymax = float(c_pts[:, 0].max()), float(c_pts[:, 1].max())
    ink_w = xmax - xmin
    ink_h = ymax - ymin

    return {
        "name": doc.name,
        "single_open_stroke": (len(doc.strokes) == 1 and not st.closed and len(doc.rules) == 0),
        "knot_count": len(st.knots),
        "spine_cubic_count": len(segs),
        "outline_cubic_count": len(contour),
        "arc_length_px": round(L, 2),
        "ink_bbox_xyxy": [round(xmin, 1), round(ymin, 1), round(xmax, 1), round(ymax, 1)],
        "ink_width_px": round(ink_w, 1),
        "ink_height_px": round(ink_h, 1),
        "aspect_ratio": round(ink_w / max(ink_h, 1.0), 3),
        "smooth_knot_max_pos_jump_px": round(max(smooth_pos_jumps, default=0.0), 6),
        "smooth_knot_max_tangent_jump_deg": round(max(smooth_tan_jumps_deg, default=0.0), 5),
        "smooth_knot_median_kappa_jump": round(float(np.median(smooth_kappa_jumps)) if smooth_kappa_jumps else 0.0, 6),
        "smooth_knot_max_kappa_jump": round(max(smooth_kappa_jumps, default=0.0), 6),
        "interior_corner_count": len(corner_knots),
        "corner_knots": corner_knots,
        "tagged_transitions": tagged_transitions,
        "width_min_px": round(float(np.min(w_tot)), 3),
        "width_p10_px": round(float(np.percentile(w_tot, 10)), 3),
        "width_median_px": round(float(np.median(w_tot)), 3),
        "width_p90_px": round(float(np.percentile(w_tot, 90)), 3),
        "width_max_px": round(float(np.max(w_tot)), 3),
        "width_contrast_p90_p10": round(float(np.percentile(w_tot, 90) / max(np.percentile(w_tot, 10), 0.2)), 3),
        "max_abs_dw_ds": round(float(np.max(np.abs(dw_ds))), 4),
        "max_inner_curvature_offset_ratio": round(max_inner_ratio, 4),
        "cusp_clamped_samples": clamped_count,
        "self_crossing_count": len(crossings),
        "self_crossings": crossings,
        "unexpected_boundary_kink_count": len(boundary_kinks),
        "unexpected_boundary_kinks": boundary_kinks[:12],
        "pass_all_numeric_checks": (
            max(smooth_pos_jumps, default=0.0) < 1e-4
            and max(smooth_tan_jumps_deg, default=0.0) < 0.05
            and max_inner_ratio < 0.80
            and clamped_count == 0
            and len(boundary_kinks) == 0
        ),
    }
