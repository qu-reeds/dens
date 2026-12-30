"""First-class intrinsic-curvature composition engine for the `dens` wordmark.

Constructs each `dens` wordmark directly in signed curvature space kappa_norm(u)
using smooth C^inf asymmetric curvature lobes derived from Deplume's
`offhand_ornamental_v2.style.json` priors, optimizes calligraphic proportions
directly on the smooth gesture parameters (zero Hobby knots, zero welded arcs),
and projects onto a first-class cubic B-spline `IntrinsicSpineSpec`.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from scipy.interpolate import BSpline, LSQUnivariateSpline
from scipy.optimize import least_squares

from deplume import (
    CanvasSpec,
    ContinuousWidthSpec,
    DeplumeDocument,
    IntrinsicSpineSpec,
    PenSpec,
    StrokeSpec,
    TerminalSpec,
    document_to_svg,
    evaluate_intrinsic_spine_spec,
    verify_stroke_export_bounds,
)


import os
import deplume as _deplume_pkg


def _resolve_profile_v2_path() -> Path:
    env_root = os.environ.get("DEPLUME_ROOT")
    if env_root:
        p = Path(env_root) / "corpus" / "profiles" / "offhand_ornamental_v2.style.json"
        if p.exists():
            return p
    # Editable install: <deplume_repo>/src/deplume/__init__.py
    pkg_repo = Path(_deplume_pkg.__file__).resolve().parent.parent.parent
    p = pkg_repo / "corpus" / "profiles" / "offhand_ornamental_v2.style.json"
    if p.exists():
        return p
    raise FileNotFoundError(
        "Could not locate corpus/profiles/offhand_ornamental_v2.style.json; set DEPLUME_ROOT."
    )


def load_v2_profile() -> dict:
    return json.loads(_resolve_profile_v2_path().read_text())


@dataclass
class CurvatureLobe:
    """One smooth C^inf asymmetric signed-curvature gesture lobe on u in [0, 1].

    In Y-down screen coordinates (x right, y down):
      - dtheta_deg > 0 turns CLOCKWISE (e.g. top arch of n, top & belly of s)
      - dtheta_deg < 0 turns COUNTER-CLOCKWISE (e.g. d bowl, d ascender apex, e eye, n foot turn, baseline joins)
    """

    name: str
    center: float          # normalized arc-length center in (0, 1)
    dtheta_deg: float      # exact signed turning angle contributed by this lobe
    sigma: float           # angular spread in normalized u (smaller = crisper turnaround)
    asym: float = 0.0      # smooth teardrop asymmetry in [-0.45, +0.45]
    # Bounds for gesture-level optimization (offsets relative to nominal)
    c_tol: float = 0.025
    dt_tol: float = 22.0
    sig_lo: float = 0.72
    sig_hi: float = 1.45
    free_center: bool = True
    free_dtheta: bool = True
    free_sigma: bool = True


@dataclass
class IntrinsicDuctus:
    """Parametric intrinsic-curvature program for a single continuous `dens` stroke."""

    name: str
    theta0_deg: float
    length: float
    lobes: list[CurvatureLobe]
    carrier_c0: float = 0.0
    carrier_c1: float = 0.0
    carrier_c2: float = 0.0
    sample_density_per_turn: int = 240
    n_interior_knots: int = 140
    meta: dict = field(default_factory=dict)


def _cumtrapz_uniform(vals: np.ndarray, du: float) -> np.ndarray:
    out = np.zeros_like(vals, dtype=np.float64)
    if len(vals) > 1:
        out[1:] = np.cumsum(0.5 * (vals[:-1] + vals[1:]), axis=0) * du
    return out


def eval_lobe_basis(u: np.ndarray, center: float, sigma: float, asym: float) -> np.ndarray:
    """Evaluate a C^inf smooth asymmetric unimodal bell normalized to unit integral on [0, 1]."""
    sig = max(float(sigma), 1e-4)
    a = float(np.clip(asym, -0.45, 0.45))
    z = u - float(center)
    sig_eff = sig * (1.0 + a * np.tanh(z / sig))
    raw = np.exp(-0.5 * (z / sig_eff) ** 2)
    du = float(u[1] - u[0])
    area = float(np.trapezoid(raw, dx=du))
    if area < 1e-12:
        return np.zeros_like(u)
    return raw / area


def evaluate_ductus(
    ductus: IntrinsicDuctus,
    *,
    n_samples: int = 1600,
) -> dict[str, np.ndarray]:
    """Integrate an `IntrinsicDuctus` directly from signed curvature kappa_norm(u)."""
    u = np.linspace(0.0, 1.0, n_samples)
    du = float(u[1] - u[0])
    uc = u - 0.5
    kappa_norm = (
        float(ductus.carrier_c0)
        + float(ductus.carrier_c1) * uc
        + float(ductus.carrier_c2) * (uc ** 2)
    )
    for lobe in ductus.lobes:
        basis = eval_lobe_basis(u, lobe.center, lobe.sigma, lobe.asym)
        kappa_norm = kappa_norm + math.radians(float(lobe.dtheta_deg)) * basis

    theta = math.radians(float(ductus.theta0_deg)) + _cumtrapz_uniform(kappa_norm, du)
    L = float(ductus.length)
    x = L * _cumtrapz_uniform(np.cos(theta), du)
    y = L * _cumtrapz_uniform(np.sin(theta), du)
    xy = np.column_stack([x, y])
    s = u * L
    kappa = kappa_norm / L
    return {
        "u": u,
        "s": s,
        "xy": xy,
        "theta": theta,
        "kappa": kappa,
        "kappa_norm": kappa_norm,
    }


def _adaptive_interior_knots(u: np.ndarray, kappa_norm: np.ndarray, n_inner: int) -> np.ndarray:
    """Place cubic B-spline interior knots slightly denser where |dkappa/du| and |kappa| are large."""
    dk = np.abs(np.gradient(kappa_norm, u, edge_order=2))
    weight = 0.25 + np.sqrt(np.abs(kappa_norm) + 0.5) + 0.12 * np.sqrt(dk + 0.5)
    cdf = _cumtrapz_uniform(weight, float(u[1] - u[0]))
    cdf = cdf / max(float(cdf[-1]), 1e-12)
    targets = np.linspace(0.0, 1.0, n_inner + 2)[1:-1]
    inner = np.interp(targets, cdf, u)
    # Enforce strictly increasing spacing with safe margins from endpoints
    inner = np.clip(inner, 1e-4, 1.0 - 1e-4)
    inner = np.sort(inner)
    for i in range(1, len(inner)):
        if inner[i] <= inner[i - 1] + 2e-5:
            inner[i] = inner[i - 1] + 2e-5
    inner = np.clip(inner, 1e-4, 1.0 - 1e-4)
    # Deduplicate any edge collisions
    keep = [inner[0]]
    for val in inner[1:]:
        if val > keep[-1] + 1e-5:
            keep.append(val)
    return np.asarray(keep, dtype=np.float64)


def ductus_to_intrinsic_spine_spec(
    ductus: IntrinsicDuctus,
    *,
    pad: float = 36.0,
    target_canvas_scale: float = 1.0,
) -> tuple[IntrinsicSpineSpec, dict]:
    """Project an `IntrinsicDuctus` onto a first-class cubic B-spline `IntrinsicSpineSpec`.

    Returns `(spec, diagnostics)` where diagnostics verifies B-spline curvature & XY fidelity.
    """
    ev = evaluate_ductus(ductus, n_samples=2200)
    u = ev["u"]
    kn = ev["kappa_norm"]
    inner = _adaptive_interior_knots(u, kn, ductus.n_interior_knots)
    spl = LSQUnivariateSpline(u, kn, inner, k=3)
    knots_full = spl.get_knots()  # interior + endpoints [0, ..., 1]
    inner_out = [round(float(t), 7) for t in knots_full[1:-1]]
    coeffs_out = [round(float(c), 6) for c in spl.get_coeffs()]

    # Verify exact B-spline reconstruction using Deplume's native evaluator
    L_scaled = float(ductus.length) * float(target_canvas_scale)
    spec_raw = IntrinsicSpineSpec(
        kind="bspline_kappa",
        x0=0.0,
        y0=0.0,
        theta0_rad=round(math.radians(float(ductus.theta0_deg)), 7),
        length=round(L_scaled, 4),
        scale=1.0,
        sample_density_per_turn=int(ductus.sample_density_per_turn),
        degree=3,
        curvature_scale=None,
        interior_knots=inner_out,
        coeffs=coeffs_out,
    )
    ev_sp = evaluate_intrinsic_spine_spec(spec_raw)
    xy_sp = ev_sp["xy"]
    xmin, ymin = xy_sp.min(axis=0)
    xmax, ymax = xy_sp.max(axis=0)
    spec = spec_raw.model_copy(
        update={
            "x0": round(float(-xmin + pad), 4),
            "y0": round(float(-ymin + pad), 4),
        }
    )

    # Compare analytic ductus vs B-spline on same grid
    ev_sp_cmp = evaluate_intrinsic_spine_spec(spec_raw, n_samples=len(u))
    xy_ana = ev["xy"] * float(target_canvas_scale)
    xy_err = np.linalg.norm(ev_sp_cmp["xy"] - xy_ana, axis=1)
    kn_err = np.abs(ev_sp_cmp["kappa_norm"] - kn)
    dk_ds = np.gradient(ev_sp["kappa"], ev_sp["s"], edge_order=2)

    diag = {
        "canvas_w": int(math.ceil(xmax - xmin + 2.0 * pad)),
        "canvas_h": int(math.ceil(ymax - ymin + 2.0 * pad)),
        "n_coeffs": len(coeffs_out),
        "n_interior_knots": len(inner_out),
        "n_eval_samples": int(len(ev_sp["u"])),
        "bspline_max_xy_err_px": round(float(xy_err.max()), 5),
        "bspline_max_kn_err": round(float(kn_err.max()), 5),
        "max_abs_kappa_px_inv": round(float(np.max(np.abs(ev_sp["kappa"]))), 5),
        "min_radius_of_curv_px": round(float(1.0 / max(np.max(np.abs(ev_sp["kappa"])), 1e-9)), 3),
        "max_abs_dk_ds": round(float(np.max(np.abs(dk_ds))), 6),
    }
    return spec, diag


def optimize_ductus(
    base: IntrinsicDuctus,
    residual_fn: Callable[[IntrinsicDuctus, dict[str, np.ndarray]], list[float]],
    *,
    allow_theta0: bool = True,
    theta0_tol_deg: float = 10.0,
    allow_length: bool = True,
    length_frac_tol: float = 0.14,
    max_nfev: int = 220,
    n_samples: int = 900,
) -> tuple[IntrinsicDuctus, dict]:
    """Optimize smooth intrinsic gesture parameters directly via bounded least squares."""
    x0_list: list[float] = []
    lo_list: list[float] = []
    hi_list: list[float] = []
    param_map: list[tuple[str, int]] = []

    if allow_theta0:
        x0_list.append(float(base.theta0_deg))
        lo_list.append(float(base.theta0_deg) - theta0_tol_deg)
        hi_list.append(float(base.theta0_deg) + theta0_tol_deg)
        param_map.append(("theta0", -1))

    if allow_length:
        x0_list.append(float(base.length))
        lo_list.append(float(base.length) * (1.0 - length_frac_tol))
        hi_list.append(float(base.length) * (1.0 + length_frac_tol))
        param_map.append(("length", -1))

    for i, lobe in enumerate(base.lobes):
        if lobe.free_center:
            x0_list.append(float(lobe.center))
            lo_list.append(max(0.012, float(lobe.center) - lobe.c_tol))
            hi_list.append(min(0.988, float(lobe.center) + lobe.c_tol))
            param_map.append(("center", i))
        if lobe.free_dtheta:
            x0_list.append(float(lobe.dtheta_deg))
            lo_list.append(float(lobe.dtheta_deg) - lobe.dt_tol)
            hi_list.append(float(lobe.dtheta_deg) + lobe.dt_tol)
            param_map.append(("dtheta", i))
        if lobe.free_sigma:
            x0_list.append(float(lobe.sigma))
            lo_list.append(max(0.0028, float(lobe.sigma) * lobe.sig_lo))
            hi_list.append(min(0.25, float(lobe.sigma) * lobe.sig_hi))
            param_map.append(("sigma", i))

    x0_arr = np.asarray(x0_list, dtype=np.float64)
    lo_arr = np.asarray(lo_list, dtype=np.float64)
    hi_arr = np.asarray(hi_list, dtype=np.float64)

    def unpack(x: np.ndarray) -> IntrinsicDuctus:
        lobes_new = [
            CurvatureLobe(
                name=lb.name,
                center=lb.center,
                dtheta_deg=lb.dtheta_deg,
                sigma=lb.sigma,
                asym=lb.asym,
                c_tol=lb.c_tol,
                dt_tol=lb.dt_tol,
                sig_lo=lb.sig_lo,
                sig_hi=lb.sig_hi,
                free_center=lb.free_center,
                free_dtheta=lb.free_dtheta,
                free_sigma=lb.free_sigma,
            )
            for lb in base.lobes
        ]
        th0 = float(base.theta0_deg)
        L = float(base.length)
        for val, (kind, idx) in zip(x, param_map):
            if kind == "theta0":
                th0 = float(val)
            elif kind == "length":
                L = float(val)
            elif kind == "center":
                lobes_new[idx].center = float(val)
            elif kind == "dtheta":
                lobes_new[idx].dtheta_deg = float(val)
            elif kind == "sigma":
                lobes_new[idx].sigma = float(val)
        return IntrinsicDuctus(
            name=base.name,
            theta0_deg=th0,
            length=L,
            lobes=lobes_new,
            carrier_c0=base.carrier_c0,
            carrier_c1=base.carrier_c1,
            carrier_c2=base.carrier_c2,
            sample_density_per_turn=base.sample_density_per_turn,
            n_interior_knots=base.n_interior_knots,
            meta=dict(base.meta),
        )

    def fun(x: np.ndarray) -> np.ndarray:
        d_cur = unpack(x)
        ev = evaluate_ductus(d_cur, n_samples=n_samples)
        res = list(residual_fn(d_cur, ev))
        # Gentle regularization toward nominal smooth gesture parameters
        for val, nom, (kind, idx) in zip(x, x0_arr, param_map):
            if kind == "center":
                res.append((val - nom) / 0.04)
            elif kind == "dtheta":
                res.append((val - nom) / 35.0)
            elif kind == "sigma":
                res.append((val - nom) / max(0.35 * nom, 0.004))
            elif kind == "theta0":
                res.append((val - nom) / 15.0)
            elif kind == "length":
                res.append((val - nom) / (0.25 * nom))
        return np.asarray(res, dtype=np.float64)

    sol = least_squares(fun, x0_arr, bounds=(lo_arr, hi_arr), max_nfev=max_nfev, ftol=1e-5, xtol=1e-5)
    best = unpack(sol.x)
    return best, {
        "success": bool(sol.success),
        "cost": round(float(sol.cost), 5),
        "nfev": int(sol.nfev),
        "message": str(sol.message),
    }


def sample_at_u(ev: dict[str, np.ndarray], u_val: float) -> tuple[float, float, float]:
    """Interpolate (x, y, theta_deg) at normalized u in [0, 1]."""
    u = ev["u"]
    x = float(np.interp(u_val, u, ev["xy"][:, 0]))
    y = float(np.interp(u_val, u, ev["xy"][:, 1]))
    th = float(np.interp(u_val, u, np.degrees(ev["theta"])))
    return x, y, th


def build_document(
    spec: IntrinsicSpineSpec,
    canvas_w: int,
    canvas_h: int,
    *,
    stroke_id: str,
    continuous_width: ContinuousWidthSpec,
    ink_color: str = "#141414",
    background: str = "#fdfdfc",
    taper_start: float = 0.018,
    taper_end: float = 0.024,
    tip_radius: float = 0.22,
) -> DeplumeDocument:
    """Assemble a single-continuous-stroke first-class Deplume document."""
    pen = PenSpec(
        id="default",
        kind="pointed_flex",
        min_width=0.35,
        max_width=18.0,
        nib_angle_deg=55.0,
    )
    stroke = StrokeSpec(
        id=stroke_id,
        group="wordmark",
        pen_id="default",
        knots=[],
        closed=False,
        intrinsic_spine=spec,
        continuous_width=continuous_width,
        start_terminal=TerminalSpec(kind="taper", taper_fraction=taper_start, tip_radius=tip_radius),
        end_terminal=TerminalSpec(kind="taper", taper_fraction=taper_end, tip_radius=tip_radius),
        width_scale=1.0,
    )
    return DeplumeDocument(
        canvas=CanvasSpec(width=canvas_w, height=canvas_h, background=background, ink_color=ink_color),
        pens=[pen],
        strokes=[stroke],
    )
