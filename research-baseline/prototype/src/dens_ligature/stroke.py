"""Asymmetric variable-width stroke expansion and tangent-blended teardrop/ball terminals.

Uses C2 natural cubic splines for left/right asymmetric width modulation (eliminating
PCHIP staircase 'sausage' pinches at knots) and fits smooth cubic Bézier offset curves
across the global continuous stroke boundary so joins are G1/G2-clean throughout.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import CubicSpline

from .geometry import CalligraphicPen, CubicSeg, SpineKnot, solve_hobby_spline


@dataclass
class TerminalSpec:
    """Cap or integrated tangent-blended ball/teardrop terminal at a stroke endpoint."""

    kind: str = "round"  # "round" | "flat" | "teardrop"
    cx: float = 0.0
    cy: float = 0.0
    rx: float = 20.0
    ry: float = 20.0
    angle_deg: float = 0.0
    phi_l_deg: float | None = None
    phi_r_deg: float | None = None
    neck_t_l: float = 0.42
    neck_t_r: float = 0.42
    bulb_t_l: float = 0.42
    bulb_t_r: float = 0.42


@dataclass
class StrokeSpec:
    name: str
    knots: list[SpineKnot]
    start_cap: TerminalSpec
    end_cap: TerminalSpec
    scale: float = 1.0
    fixed_width: float | None = None


def _ellipse_point_and_tangent(
    cx: float, cy: float, rx: float, ry: float, angle_deg: float, phi: float
) -> tuple[complex, complex]:
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    cp, sp = math.cos(phi), math.sin(phi)
    u, v = rx * cp, ry * sp
    px = cx + u * ct - v * st
    py = cy + u * st + v * ct
    du, dv = -rx * sp, ry * cp
    tx = du * ct - dv * st
    ty = du * st + dv * ct
    m = max(math.hypot(tx, ty), 1e-12)
    return complex(px, py), complex(tx / m, ty / m)


def _ellipse_arc_cubics(
    cx: float, cy: float, rx: float, ry: float, angle_deg: float, phi0: float, phi1: float
) -> list[CubicSeg]:
    delta = phi1 - phi0
    if abs(delta) < 1e-6:
        return []
    n_sub = max(1, int(math.ceil(abs(delta) / (math.pi * 0.5))))
    dphi = delta / n_sub
    alpha = (4.0 / 3.0) * math.tan(dphi * 0.25)

    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)

    def map_pt(u: float, v: float) -> complex:
        return complex(cx + u * ct - v * st, cy + u * st + v * ct)

    segs: list[CubicSeg] = []
    for k in range(n_sub):
        a0 = phi0 + k * dphi
        a1 = a0 + dphi
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0 = map_pt(rx * c0, ry * s0)
        p1 = map_pt(rx * (c0 - alpha * s0), ry * (s0 + alpha * c0))
        p2 = map_pt(rx * (c1 + alpha * s1), ry * (s1 - alpha * c1))
        p3 = map_pt(rx * c1, ry * s1)
        segs.append(CubicSeg(p0, p1, p2, p3))
    return segs


def _auto_contact_angles(
    neck_l: complex,
    tan_l: complex,
    neck_r: complex,
    tan_r: complex,
    term: TerminalSpec,
) -> tuple[float, float]:
    """Compute local ellipse contact angles (phi_l, phi_r) wrapping smoothly around the bulb crown."""
    th = math.radians(term.angle_deg)
    ct, st = math.cos(th), math.sin(th)
    c = complex(term.cx, term.cy)

    def to_local_angle(z: complex) -> float:
        d = z - c
        u = (d.real * ct + d.imag * st) / max(term.rx, 1e-6)
        v = (-d.real * st + d.imag * ct) / max(term.ry, 1e-6)
        return math.atan2(v, u)

    neck_mid = 0.5 * (neck_l + neck_r)
    ang_neck = to_local_angle(neck_mid)
    ang_l = to_local_angle(neck_l)
    ang_r = to_local_angle(neck_r)

    d_short = (ang_r - ang_l + math.pi) % (2.0 * math.pi) - math.pi
    spread = math.radians(52.0)
    if d_short > 0:
        phi_l = ang_neck - spread
        phi_r = ang_neck - 2.0 * math.pi + spread
    else:
        phi_l = ang_neck + spread
        phi_r = ang_neck + 2.0 * math.pi - spread
    return phi_l, phi_r


def build_terminal_cap(
    neck_l: complex,
    tan_l: complex,
    neck_r: complex,
    tan_r: complex,
    term: TerminalSpec,
) -> list[CubicSeg]:
    if term.kind == "flat":
        return [CubicSeg(neck_l, neck_l + (neck_r - neck_l) / 3.0, neck_r - (neck_r - neck_l) / 3.0, neck_r, is_line=True)]

    if term.kind == "round":
        mid = 0.5 * (neck_l + neck_r)
        r_vec = neck_l - mid
        r = abs(r_vec)
        if r < 1e-6:
            return []
        t_avg = tan_l + tan_r
        tm = abs(t_avg)
        t_dir = (t_avg / tm) if tm > 1e-6 else complex(-r_vec.imag / r, r_vec.real / r)
        if t_dir.real * tan_l.real + t_dir.imag * tan_l.imag < 0:
            t_dir = -t_dir
        apex = mid + t_dir * r
        k = 0.5522847498 * r
        s1 = CubicSeg(neck_l, neck_l + tan_l * k, apex + (neck_l - mid) * 0.5522847498, apex)
        s2 = CubicSeg(apex, apex + (neck_r - mid) * 0.5522847498, neck_r + tan_r * k, neck_r)
        return [s1, s2]

    if term.kind == "teardrop":
        auto_l, auto_r = _auto_contact_angles(neck_l, tan_l, neck_r, tan_r, term)
        phi_l = math.radians(term.phi_l_deg) if term.phi_l_deg is not None else auto_l
        phi_r = math.radians(term.phi_r_deg) if term.phi_r_deg is not None else auto_r
        sweep = phi_r - phi_l
        if abs(sweep) < 1e-3:
            phi_l, phi_r = auto_l, auto_r
            sweep = phi_r - phi_l
        sweep_sign = 1.0 if sweep > 0 else -1.0

        b_l, u_l = _ellipse_point_and_tangent(term.cx, term.cy, term.rx, term.ry, term.angle_deg, phi_l)
        b_r, u_r = _ellipse_point_and_tangent(term.cx, term.cy, term.rx, term.ry, term.angle_deg, phi_r)
        u_l = u_l * sweep_sign
        u_r = u_r * sweep_sign

        dl = abs(b_l - neck_l)
        c_left = CubicSeg(
            neck_l,
            neck_l + tan_l * (term.neck_t_l * dl),
            b_l - u_l * (term.bulb_t_l * dl),
            b_l,
        )
        arc_segs = _ellipse_arc_cubics(term.cx, term.cy, term.rx, term.ry, term.angle_deg, phi_l, phi_r)
        dr = abs(neck_r - b_r)
        c_right = CubicSeg(
            b_r,
            b_r + u_r * (term.bulb_t_r * dr),
            neck_r + tan_r * (term.neck_t_r * dr),
            neck_r,
        )
        return [c_left, *arc_segs, c_right]

    raise ValueError(f"Unknown terminal kind: {term.kind}")


def _fit_cubic_hermite_samples(pts: np.ndarray, t0: complex, t1: complex) -> tuple[CubicSeg, float]:
    p0, p3 = complex(pts[0]), complex(pts[-1])
    n = len(pts)
    chord = abs(p3 - p0)
    if chord < 1e-6 or n <= 2:
        return CubicSeg(p0, p0 + (p3 - p0) / 3.0, p3 - (p3 - p0) / 3.0, p3, is_line=True), 0.0

    ds = np.abs(np.diff(pts))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    tot = float(s[-1])
    if tot < 1e-9:
        return CubicSeg(p0, p0, p3, p3, is_line=True), 0.0
    u = s / tot
    om = 1.0 - u
    b0 = om**3
    b1 = 3.0 * (om**2) * u
    b2 = 3.0 * om * (u**2)
    b3 = u**3

    base = p0 * (b0 + b1) + p3 * (b2 + b3)
    rhs = pts - base
    v1 = b1 * t0
    v2 = -b2 * t1

    m11 = float(np.sum(v1.real**2 + v1.imag**2))
    m12 = float(np.sum(v1.real * v2.real + v1.imag * v2.imag))
    m22 = float(np.sum(v2.real**2 + v2.imag**2))
    r1 = float(np.sum(v1.real * rhs.real + v1.imag * rhs.imag))
    r2 = float(np.sum(v2.real * rhs.real + v2.imag * rhs.imag))

    det = m11 * m22 - m12 * m12
    if det > 1e-12:
        a = (m22 * r1 - m12 * r2) / det
        b = (-m12 * r1 + m11 * r2) / det
    else:
        a = b = chord / 3.0

    a = min(max(a, 0.08 * chord), 0.72 * chord)
    b = min(max(b, 0.08 * chord), 0.72 * chord)

    seg = CubicSeg(p0, p0 + t0 * a, p3 - t1 * b, p3)
    err = float(np.max(np.abs(seg.points_vec(u) - pts)))
    return seg, err


def _fit_offset_curve_adaptive(
    pts: np.ndarray,
    tans: np.ndarray,
    tol: float = 0.12,
    max_depth: int = 4,
) -> list[CubicSeg]:
    # Check if chord is essentially a straight line (e.g. diagonal hairline bar)
    p0, p3 = pts[0], pts[-1]
    chord = p3 - p0
    L = abs(chord)
    if L > 1e-6:
        dir_c = chord / L
        rel = pts - p0
        perp = np.abs(rel.real * (-dir_c.imag) + rel.imag * dir_c.real)
        if float(perp.max()) <= tol * 0.5:
            return [CubicSeg(complex(p0), complex(p0 + chord / 3.0), complex(p3 - chord / 3.0), complex(p3), is_line=True)]

    seg, err = _fit_cubic_hermite_samples(pts, complex(tans[0]), complex(tans[-1]))
    if err <= tol or max_depth <= 0 or len(pts) < 9:
        return [seg]
    # Split at point of worst residual (within central 60%) for parsimonious knots!
    mid = len(pts) // 2
    left = _fit_offset_curve_adaptive(pts[: mid + 1], tans[: mid + 1], tol=tol, max_depth=max_depth - 1)
    right = _fit_offset_curve_adaptive(pts[mid:], tans[mid:], tol=tol, max_depth=max_depth - 1)
    return left + right


def _global_unit_tangents(pts: np.ndarray, s_param: np.ndarray, fallback_T: np.ndarray) -> np.ndarray:
    """Compute smooth global unit tangents across the full offset curve using arc-length differentiation."""
    dx = np.gradient(pts.real, s_param, edge_order=2)
    dy = np.gradient(pts.imag, s_param, edge_order=2)
    d = dx + 1j * dy
    mags = np.abs(d)
    out = np.where(mags > 1e-7, d / np.maximum(mags, 1e-7), fallback_T)
    dot_ok = (out.real * fallback_T.real + out.imag * fallback_T.imag) > 0.15
    return np.where(dot_ok, out, fallback_T)


def _eval_smooth_width(knot_s: np.ndarray, w_knots: np.ndarray, s_eval: np.ndarray) -> np.ndarray:
    """Evaluate C2-smooth width profile along arc length using natural CubicSpline."""
    if len(knot_s) <= 1:
        return np.full_like(s_eval, w_knots[0])
    if len(knot_s) == 2:
        return np.interp(s_eval, knot_s, w_knots)
    cs = CubicSpline(knot_s, w_knots, bc_type="natural")
    return np.clip(cs(s_eval), 0.08, 4.0)


def expand_stroke(
    stroke: StrokeSpec,
    pen: CalligraphicPen,
    fit_tol: float = 0.12,
    samples_per_seg: int = 33,
) -> tuple[list[CubicSeg], list[CubicSeg]]:
    """Expand a StrokeSpec into a smooth G1/G2 closed cubic contour and solved Hobby G2 spine."""
    spine_segs = solve_hobby_spline(stroke.knots)
    if not spine_segs:
        return [], []

    seg_lens = [s.length() for s in spine_segs]
    knot_s = np.concatenate([[0.0], np.cumsum(seg_lens)])
    if knot_s[-1] < 1e-6:
        return [], spine_segs

    wl_knots = np.array([k.wl for k in stroke.knots], dtype=np.float64)
    wr_knots = np.array([k.wr for k in stroke.knots], dtype=np.float64)

    # Sample the ENTIRE stroke into continuous global arrays (split only at explicit corner knots!)
    # Identify runs separated by corner knots (or line-to-line corners)
    n_segs = len(spine_segs)
    run_starts = [0]
    for i in range(1, n_segs):
        if stroke.knots[i].point_type == "corner":
            run_starts.append(i)
    run_starts.append(n_segs)

    left_cubics: list[CubicSeg] = []
    right_cubics: list[CubicSeg] = []

    first_nl = first_nr = 0j
    first_tl = first_tr = 1 + 0j
    last_nl = last_nr = 0j
    last_tl = last_tr = 1 + 0j

    for r_idx in range(len(run_starts) - 1):
        seg_a, seg_b = run_starts[r_idx], run_starts[r_idx + 1]
        c_list, T_list, s_list = [], [], []
        for idx in range(seg_a, seg_b):
            seg = spine_segs[idx]
            ts = np.linspace(0.0, 1.0, samples_per_seg)
            c_pts = seg.points_vec(ts)
            c_d1 = seg.deriv_vec(ts)
            speeds = np.maximum(np.abs(c_d1), 1e-9)
            T = c_d1 / speeds
            if abs(c_d1[0]) < 1e-7:
                T[0] = seg.unit_tangent(0.0)
            if abs(c_d1[-1]) < 1e-7:
                T[-1] = seg.unit_tangent(1.0)
            seg_ds = np.abs(np.diff(c_pts))
            local_s = np.concatenate([[0.0], np.cumsum(seg_ds)])
            s_glob = knot_s[idx] + local_s * (seg_lens[idx] / max(float(local_s[-1]), 1e-9))

            if idx > seg_a:
                c_pts, T, s_glob = c_pts[1:], T[1:], s_glob[1:]
            c_list.append(c_pts)
            T_list.append(T)
            s_list.append(s_glob)

        c_all = np.concatenate(c_list)
        T_all = np.concatenate(T_list)
        s_all = np.concatenate(s_list)
        # Ensure strictly increasing s_all for np.gradient
        s_all = s_all + np.linspace(0.0, 1e-6, len(s_all))
        N_L = 1j * T_all

        if stroke.fixed_width is not None:
            pen_h = np.full(len(c_all), stroke.fixed_width * 0.5 * stroke.scale)
        else:
            pen_h = np.array([pen.half_width(t.real, t.imag) * stroke.scale for t in T_all], dtype=np.float64)

        hl = np.maximum(pen_h * _eval_smooth_width(knot_s, wl_knots, s_all), 0.2)
        hr = np.maximum(pen_h * _eval_smooth_width(knot_s, wr_knots, s_all), 0.2)

        pts_l = c_all + N_L * hl
        pts_r = c_all - N_L * hr

        tans_l = _global_unit_tangents(pts_l, s_all, T_all)
        tans_r = _global_unit_tangents(pts_r, s_all, T_all)

        if r_idx == 0:
            first_nl, first_nr = complex(pts_l[0]), complex(pts_r[0])
            first_tl, first_tr = complex(tans_l[0]), complex(tans_r[0])
        if r_idx == len(run_starts) - 2:
            last_nl, last_nr = complex(pts_l[-1]), complex(pts_r[-1])
            last_tl, last_tr = complex(tans_l[-1]), complex(tans_r[-1])

        # Fit smooth parsimonious cubics globally across this entire C2 run!
        # Split cleanly at inflection/high-turn chunks of ~120 px so adaptive depth stays tight & smooth
        total_len = float(s_all[-1] - s_all[0])
        n_chunks = max(1, int(round(total_len / 135.0)))
        chunk_edges = np.linspace(0, len(pts_l) - 1, n_chunks + 1, dtype=int)
        for ck in range(n_chunks):
            i0, i1 = int(chunk_edges[ck]), int(chunk_edges[ck + 1])
            if i1 <= i0 + 1:
                continue
            left_cubics.extend(_fit_offset_curve_adaptive(pts_l[i0 : i1 + 1], tans_l[i0 : i1 + 1], tol=fit_tol, max_depth=4))
            right_cubics.extend(_fit_offset_curve_adaptive(pts_r[i0 : i1 + 1], tans_r[i0 : i1 + 1], tol=fit_tol, max_depth=4))

    end_cap_segs = build_terminal_cap(last_nl, last_tl, last_nr, last_tr, stroke.end_cap)
    right_rev = [CubicSeg(s.p3, s.p2, s.p1, s.p0, is_line=s.is_line) for s in reversed(right_cubics)]
    start_cap_segs = build_terminal_cap(first_nr, -first_tr, first_nl, -first_tl, stroke.start_cap)

    return left_cubics + end_cap_segs + right_rev + start_cap_segs, spine_segs
