"""Stage 1 (Iteration 4 — Final Unweighted Geometry): First-class intrinsic-curvature `dens` spines.

Final unweighted geometric polish:
- C1 (Canopy Crown): tighter sculpted `d` bowl, full-baseline `n` leg 1, soaring canopy arch.
- C2 (Whorl & Under-Blade): authentic 1-turn Dennis breast-whorl strictly left/above `d`
  unwinding smoothly into `d`'s bowl + sleek under-blade clearing baseline generously.
- C3 (Editorial Scroll): retained near-perfect Iteration 3 geometry with crisp tucked `d` crown.
- C4 (Return Oval Frame): tighter closed `s` lower belly before sweeping into the grand return oval.
- C5 (Ribbon-Foot Canopy): loftier open crest above `d-e-n`, tighter `d` bowl, jewel CW ribbon-foot `n`.
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from compose_intrinsic import (
    CurvatureLobe,
    IntrinsicDuctus,
    ductus_to_intrinsic_spine_spec,
    optimize_ductus,
    sample_at_u,
)
from deplume import evaluate_intrinsic_spine_spec


OUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _find_lobe(ductus: IntrinsicDuctus, name: str) -> CurvatureLobe:
    for lb in ductus.lobes:
        if lb.name == name:
            return lb
    raise KeyError(name)


def _local_extrema_y(ev: dict[str, np.ndarray], u_lo: float, u_hi: float, mode: str) -> tuple[float, float, float]:
    u = ev["u"]
    mask = (u >= max(0.0, u_lo)) & (u <= min(1.0, u_hi))
    if not np.any(mask):
        x, y, _ = sample_at_u(ev, 0.5 * (u_lo + u_hi))
        return x, y, 0.5 * (u_lo + u_hi)
    idx_sub = np.where(mask)[0]
    ys = ev["xy"][idx_sub, 1]
    pick = int(np.argmin(ys) if mode == "min" else np.argmax(ys))
    idx = int(idx_sub[pick])
    return float(ev["xy"][idx, 0]), float(ev["xy"][idx, 1]), float(u[idx])


def _local_extrema_x(ev: dict[str, np.ndarray], u_lo: float, u_hi: float, mode: str) -> tuple[float, float, float]:
    u = ev["u"]
    mask = (u >= max(0.0, u_lo)) & (u <= min(1.0, u_hi))
    if not np.any(mask):
        x, y, _ = sample_at_u(ev, 0.5 * (u_lo + u_hi))
        return x, y, 0.5 * (u_lo + u_hi)
    idx_sub = np.where(mask)[0]
    xs = ev["xy"][idx_sub, 0]
    pick = int(np.argmin(xs) if mode == "min" else np.argmax(xs))
    idx = int(idx_sub[pick])
    return float(ev["xy"][idx, 0]), float(ev["xy"][idx, 1]), float(u[idx])


def _point_at_y_crossing(
    ev: dict[str, np.ndarray], u_lo: float, u_hi: float, y_target: float
) -> tuple[float, float, float]:
    u = ev["u"]
    mask = (u >= max(0.0, u_lo)) & (u <= min(1.0, u_hi))
    if not np.any(mask):
        x, y, _ = sample_at_u(ev, 0.5 * (u_lo + u_hi))
        return x, y, 0.5 * (u_lo + u_hi)
    idx_sub = np.where(mask)[0]
    ys = ev["xy"][idx_sub, 1]
    pick = int(np.argmin(np.abs(ys - y_target)))
    idx = int(idx_sub[pick])
    return float(ev["xy"][idx, 0]), float(ev["xy"][idx, 1]), float(u[idx])


def _core_letter_residuals(
    d: IntrinsicDuctus,
    ev: dict[str, np.ndarray],
    *,
    xh: float = 82.0,
    asc_h: float = 178.0,
    asc_loop_w: float = 26.0,
    d_bowl_w_frac: float = 0.54,
    pitch_de: float = 64.0,
    pitch_en: float = 58.0,
    pitch_nn: float = 42.0,
    pitch_ns: float = 62.0,
    slant_deg: float = 54.0,
    n_ribbon_loop: bool = False,
    s_close_left: bool = False,
) -> list[float]:
    res: list[float] = []
    lb = {l.name: l for l in d.lobes}

    d_bt_x, d_bt_y, u_dbt = _local_extrema_y(ev, max(0.0, lb["d_bowl_top"].center - 0.025), lb["d_bowl_top"].center + 0.025, "min")
    d_bb_x, d_bb_y, u_dbb = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
    d_ax, d_ay, u_da = _local_extrema_y(ev, lb["d_asc_apex"].center - 0.035, lb["d_asc_apex"].center + 0.035, "min")
    d_jb_x, d_jb_y, u_dj = _local_extrema_y(ev, lb["d_to_e"].center - 0.025, lb["d_to_e"].center + 0.025, "max")

    e_tx, e_ty, u_et = _local_extrema_y(ev, lb["e_eye"].center - 0.025, lb["e_eye"].center + 0.025, "min")
    e_bx, e_by, u_eb = _local_extrema_y(ev, lb["e_to_n"].center - 0.025, lb["e_to_n"].center + 0.025, "max")

    n1_tx, n1_ty, u_n1t = _local_extrema_y(ev, lb["n_arch1"].center - 0.025, lb["n_arch1"].center + 0.025, "min")
    n1_bx, n1_by, u_n1b = _local_extrema_y(ev, lb["n_rebound"].center - 0.025, lb["n_rebound"].center + 0.025, "max")
    n2_tx, n2_ty, u_n2t = _local_extrema_y(ev, lb["n_arch2"].center - 0.025, lb["n_arch2"].center + 0.025, "min")
    n2_bx, n2_by, u_n2b = _local_extrema_y(ev, lb["n_to_s"].center - 0.025, lb["n_to_s"].center + 0.025, "max")

    s_tx, s_ty, u_st = _local_extrema_y(ev, lb["s_peak"].center - 0.025, lb["s_peak"].center + 0.025, "min")
    s_rx, s_ry, _ = _local_extrema_x(ev, lb["s_belly"].center - 0.03, lb["s_belly"].center + 0.03, "max")
    s_bx, s_by, u_sb = _local_extrema_y(ev, lb["s_belly"].center - 0.015, lb["s_belly"].center + 0.045, "max")

    y_base = d_bb_y
    y_top = y_base - xh
    cot_s = 1.0 / math.tan(math.radians(slant_deg))
    down_target = 180.0 - slant_deg

    # 1. Strict baseline alignment across d, e, n1, n2, s
    w_base = 1.0 / 2.0
    res.append((d_jb_y - y_base) * w_base)
    res.append((e_by - y_base) * w_base)
    res.append((n1_by - (y_base + (2.0 if n_ribbon_loop else 0.0))) * (1.0 / 1.4))
    res.append((n2_by - y_base) * w_base)
    res.append((s_by - y_base) * w_base)

    # 2. Strict x-height alignment
    w_top = 1.0 / 2.4
    res.append((d_bt_y - y_top) * w_top)
    res.append((e_ty - (y_top + 1.0)) * w_top)
    res.append((n1_ty - y_top) * w_top)
    res.append((n2_ty - y_top) * w_top)
    res.append((s_ty - (y_top - 0.14 * xh)) * w_top)
    res.append((d_ay - (y_base - asc_h)) / 5.0)

    # 3. Sculpted calligraphic `d` bowl & poised ascender
    d_lx, _, _ = _local_extrema_x(ev, max(0.0, lb["d_bowl_top"].center - 0.01), lb["d_bowl_bot"].center + 0.01, "min")
    res.append(((d_jb_x - d_lx) - d_bowl_w_frac * xh) / 3.0)
    res.append(((d_jb_x - d_bb_x) - 0.29 * xh) / 3.0)

    x_stem_top, _, _ = _point_at_y_crossing(ev, u_da, u_dj, y_top)
    x_rise_top, _, _ = _point_at_y_crossing(ev, u_dbb, u_da, y_top)
    res.append(((x_stem_top - d_bt_x) - 0.15 * xh) / 3.8)
    res.append(((x_rise_top - x_stem_top) - 0.04 * xh) / 3.5)

    y_asc_mid = y_base - 0.5 * (xh + asc_h)
    x_rise_mid, _, _ = _point_at_y_crossing(ev, u_dbb, u_da, y_asc_mid)
    x_stem_mid, _, _ = _point_at_y_crossing(ev, u_da, u_dj, y_asc_mid)
    res.append(((x_rise_mid - x_stem_mid) - asc_loop_w) / 4.2)
    res.append(((d_ax - d_jb_x) - cot_s * asc_h * 0.90) / 8.0)

    # 4. Open breathing `e` eye & clean d -> e space
    e_lx, _, _ = _local_extrema_x(ev, u_et, u_eb, "min")
    e_rx, _, _ = _local_extrema_x(ev, u_dj, u_et + 0.015, "max")
    res.append(((e_rx - e_lx) - 0.48 * xh) / 4.2)
    res.append(((e_bx - d_jb_x) - pitch_de) / 4.8)
    x_e_up, _, _ = _point_at_y_crossing(ev, u_dj, u_et, y_base - 0.58 * xh)
    x_e_dn, _, _ = _point_at_y_crossing(ev, u_et, u_eb, y_base - 0.58 * xh)
    res.append(((x_e_up - x_e_dn) - 0.22 * xh) / 3.8)

    # 5. Crisp rhythmic `n`
    res.append(((n1_bx - e_bx) - pitch_en) / 4.8)
    res.append(((n2_bx - n1_bx) - pitch_nn) / 4.2)
    res.append(((n1_tx - n1_bx) - cot_s * xh * 0.92) / 5.0)
    res.append(((n2_tx - n2_bx) - cot_s * xh * 0.92) / 5.0)

    y_mid = y_base - 0.5 * xh
    x_n1_dn, _, _ = _point_at_y_crossing(ev, u_n1t, u_n1b, y_mid)
    x_n1_up, _, _ = _point_at_y_crossing(ev, u_n1b, u_n2t, y_mid)
    if not n_ribbon_loop:
        res.append(((x_n1_up - x_n1_dn) - 7.5) / 2.6)
    else:
        x_loop_l, _, _ = _local_extrema_x(ev, u_n1b - 0.025, u_n1b + 0.025, "min")
        res.append(((n1_bx - x_loop_l) - 10.5) / 2.8)
        res.append(((x_n1_up - x_n1_dn) - 3.5) / 3.2)

    # 6. Unmistakable Spencerian `s`
    res.append(((s_bx - n2_bx) - pitch_ns) / 5.0)
    res.append(((s_rx - s_tx) - 0.16 * xh) / 4.2)
    res.append(((s_rx - s_bx) - 0.36 * xh) / 4.2)
    res.append(((s_ry - (y_base - 0.36 * xh))) / 5.0)
    if s_close_left:
        # Close s counter cleanly by pulling the lower belly tuck close to s's entry stem!
        x_s_entry, _, _ = _point_at_y_crossing(ev, u_n2b, u_st, y_base - 0.24 * xh)
        res.append(((s_bx - x_s_entry) - 0.04 * xh) / 4.5)

    # 7. Consistent slant across downstrokes
    for u_a, u_b in [(u_da, u_dj), (u_n1t, u_n1b), (u_n2t, u_n2b)]:
        _, _, th_m = sample_at_u(ev, 0.5 * (u_a + u_b))
        th_mod = ((th_m + 180.0) % 360.0) - 180.0
        res.append((th_mod - down_target) / 4.8)

    # 8. Smooth curvature bound: never allow pinched turnarounds (R_min >= 4.2 px!)
    max_k = float(np.max(np.abs(ev["kappa"])))
    k_lim = 1.0 / 4.2
    if max_k > k_lim:
        res.append((max_k - k_lim) * 120.0)

    return res


def build_c1_canopy_crown() -> tuple[IntrinsicDuctus, dict]:
    """C1: Grand overhead canopy arch spiraling continuously from above `s` straight into a sculpted `d` bowl + slender ascender + buoyant right plume."""
    slant = 54.0
    base = IntrinsicDuctus(
        name="c1_canopy_crown",
        theta0_deg=-154.0,
        length=2220.0,
        lobes=[
            CurvatureLobe("canopy_arch", center=0.092, dtheta_deg=-32.0, sigma=0.058, asym=-0.12, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_bowl_top", center=0.202, dtheta_deg=-74.0, sigma=0.0095, asym=-0.08, c_tol=0.03, dt_tol=34.0),
            CurvatureLobe("d_bowl_bot", center=0.244, dtheta_deg=-176.0, sigma=0.0115, asym=0.16, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_asc_apex", center=0.352, dtheta_deg=-182.0, sigma=0.012, asym=0.12, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.464, dtheta_deg=-176.0, sigma=0.014, asym=0.10, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.530, dtheta_deg=-184.0, sigma=0.013, asym=0.14, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.592, dtheta_deg=-180.0, sigma=0.014, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.644, dtheta_deg=+180.0, sigma=0.0115, asym=-0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_rebound", center=0.704, dtheta_deg=-180.0, sigma=0.0046, asym=0.0, c_tol=0.025, dt_tol=24.0, sig_lo=0.78, sig_hi=1.35),
            CurvatureLobe("n_arch2", center=0.760, dtheta_deg=+180.0, sigma=0.0115, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_to_s", center=0.814, dtheta_deg=-176.0, sigma=0.014, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("s_peak", center=0.868, dtheta_deg=+124.0, sigma=0.0052, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("s_belly", center=0.914, dtheta_deg=+138.0, sigma=0.014, asym=-0.10, c_tol=0.025, dt_tol=28.0),
            CurvatureLobe("s_foot_exit", center=0.952, dtheta_deg=+122.0, sigma=0.0085, asym=0.16, c_tol=0.02, dt_tol=34.0),
            CurvatureLobe("exit_plume", center=0.980, dtheta_deg=+18.0, sigma=0.022, asym=0.0, c_tol=0.015, dt_tol=25.0),
        ],
        meta={"slant_deg": slant, "topology": "canopy_crown", "n_style": "smooth_ccw_retrace"},
    )

    def residuals(d: IntrinsicDuctus, ev: dict[str, np.ndarray]) -> list[float]:
        res = _core_letter_residuals(
            d, ev, xh=82.0, asc_h=178.0, asc_loop_w=24.0, d_bowl_w_frac=0.52,
            pitch_de=64.0, pitch_en=58.0, pitch_nn=42.0, pitch_ns=62.0, slant_deg=slant,
        )
        lb = {l.name: l for l in d.lobes}
        _, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        s_bx, _, _ = _local_extrema_y(ev, lb["s_belly"].center - 0.015, lb["s_belly"].center + 0.04, "max")
        x0, y0, _ = sample_at_u(ev, 0.0)
        _, can_ty, _ = _local_extrema_y(ev, 0.0, lb["d_bowl_top"].center, "min")
        res.append(((x0 - (s_bx + 48.0)) / 18.0))
        res.append(((y0 - (d_bb_y - 122.0)) / 14.0))
        res.append(((can_ty - (d_bb_y - 156.0)) / 12.0))
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((xe - (s_bx + 92.0)) / 14.0))
        res.append(((ye - (d_bb_y - 38.0)) / 12.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=360)


def build_c2_whorl_underblade() -> tuple[IntrinsicDuctus, dict]:
    """C2: True 1-turn Dennis Breast-Whorl strictly LEFT/UPPER-LEFT of `d`, spiraling CCW straight into `d`'s bowl + authoritative leftward under-blade cleanly below the baseline."""
    slant = 51.0
    base = IntrinsicDuctus(
        name="c2_whorl_underblade",
        theta0_deg=+138.0,  # starts inside open eye LEFT of d heading down-left, sweeps 1 full CCW oval turn strictly left/above d into d bowl!
        length=2740.0,
        lobes=[
            # Organic asymmetric 1-turn Dennis breast-whorl strictly left of d: +138° -> 0° -> -55° -> -180° -> -232° (+128° into d bowl!)
            CurvatureLobe("whorl_bot", center=0.046, dtheta_deg=-186.0, sigma=0.022, asym=0.20, c_tol=0.025, dt_tol=32.0),
            CurvatureLobe("whorl_top", center=0.132, dtheta_deg=-162.0, sigma=0.026, asym=-0.16, c_tol=0.025, dt_tol=34.0),
            CurvatureLobe("d_bowl_top", center=0.188, dtheta_deg=-26.0, sigma=0.014, asym=-0.10, c_tol=0.025, dt_tol=32.0),
            CurvatureLobe("d_bowl_bot", center=0.236, dtheta_deg=-178.0, sigma=0.012, asym=0.16, c_tol=0.025, dt_tol=28.0),
            CurvatureLobe("d_asc_apex", center=0.332, dtheta_deg=-184.0, sigma=0.0125, asym=0.14, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.432, dtheta_deg=-176.0, sigma=0.013, asym=0.10, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.490, dtheta_deg=-184.0, sigma=0.012, asym=0.14, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.546, dtheta_deg=-180.0, sigma=0.013, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.594, dtheta_deg=+180.0, sigma=0.0105, asym=-0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_rebound", center=0.646, dtheta_deg=-180.0, sigma=0.0042, asym=0.0, c_tol=0.025, dt_tol=24.0, sig_lo=0.78, sig_hi=1.35),
            CurvatureLobe("n_arch2", center=0.696, dtheta_deg=+180.0, sigma=0.0105, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_to_s", center=0.746, dtheta_deg=-176.0, sigma=0.013, asym=0.06, c_tol=0.025, dt_tol=24.0),
            # s belly curls cleanly left past its stem, drops gracefully ~34px below baseline, then sweeps far left as an authoritative under-blade!
            CurvatureLobe("s_peak", center=0.794, dtheta_deg=+124.0, sigma=0.0048, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("s_belly", center=0.836, dtheta_deg=+144.0, sigma=0.0125, asym=-0.10, c_tol=0.025, dt_tol=30.0),
            CurvatureLobe("under_drop", center=0.876, dtheta_deg=-40.0, sigma=0.017, asym=0.10, c_tol=0.025, dt_tol=34.0),
            CurvatureLobe("under_blade_sweep", center=0.942, dtheta_deg=+14.0, sigma=0.045, asym=-0.15, c_tol=0.025, dt_tol=28.0),
        ],
        meta={"slant_deg": slant, "topology": "whorl_underblade", "n_style": "smooth_ccw_retrace"},
    )

    def residuals(d: IntrinsicDuctus, ev: dict[str, np.ndarray]) -> list[float]:
        res = _core_letter_residuals(
            d, ev, xh=82.0, asc_h=178.0, asc_loop_w=26.0, d_bowl_w_frac=0.56,
            pitch_de=66.0, pitch_en=60.0, pitch_nn=44.0, pitch_ns=64.0, slant_deg=slant, s_close_left=True,
        )
        lb = {l.name: l for l in d.lobes}
        d_bb_x, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        # Whorl eye sits cleanly to the LEFT of d, sweeping down-left, up-right, over top-left of d into d bowl!
        x0, y0, _ = sample_at_u(ev, 0.0)
        w_lx, _, _ = _local_extrema_x(ev, 0.0, lb["whorl_top"].center, "min")
        _, w_by, _ = _local_extrema_y(ev, 0.0, lb["whorl_top"].center, "max")
        _, w_ty, _ = _local_extrema_y(ev, lb["whorl_bot"].center, lb["d_bowl_top"].center, "min")
        res.append(((x0 - (d_bb_x - 62.0)) / 14.0))
        res.append(((y0 - (d_bb_y - 78.0)) / 14.0))
        res.append(((w_lx - (d_bb_x - 104.0)) / 14.0))
        res.append(((w_by - (d_bb_y - 8.0)) / 12.0))
        res.append(((w_ty - (d_bb_y - 134.0)) / 12.0))
        # Under-blade clears baseline generously (~36px below baseline) and tapers below/left of d!
        _, ym1, _ = sample_at_u(ev, 0.91)
        _, ym2, _ = sample_at_u(ev, 0.955)
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((ym1 - (d_bb_y + 34.0)) / 8.0))
        res.append(((ym2 - (d_bb_y + 40.0)) / 8.0))
        res.append(((xe - (d_bb_x - 84.0)) / 18.0))
        res.append(((ye - (d_bb_y + 32.0)) / 10.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=380)


def build_c3_editorial_scroll() -> tuple[IntrinsicDuctus, dict]:
    """C3: Upright editorial restraint (59° slant), spotless tucked `d` entry, broad unfurled teardrop ascender scroll, crisp rhythm, poised rising plume."""
    slant = 59.0
    base = IntrinsicDuctus(
        name="c3_editorial_scroll",
        theta0_deg=-152.0,
        length=1800.0,
        lobes=[
            CurvatureLobe("d_bowl_top", center=0.018, dtheta_deg=-86.0, sigma=0.014, asym=-0.10, c_tol=0.012, dt_tol=32.0),
            CurvatureLobe("d_bowl_bot", center=0.078, dtheta_deg=-178.0, sigma=0.014, asym=0.15, c_tol=0.022, dt_tol=26.0),
            CurvatureLobe("d_asc_apex", center=0.228, dtheta_deg=-184.0, sigma=0.024, asym=0.22, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.382, dtheta_deg=-174.0, sigma=0.015, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.462, dtheta_deg=-184.0, sigma=0.014, asym=0.12, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.538, dtheta_deg=-180.0, sigma=0.015, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.602, dtheta_deg=+180.0, sigma=0.0125, asym=-0.05, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_rebound", center=0.666, dtheta_deg=-180.0, sigma=0.0052, asym=0.0, c_tol=0.025, dt_tol=24.0, sig_lo=0.78, sig_hi=1.35),
            CurvatureLobe("n_arch2", center=0.730, dtheta_deg=+180.0, sigma=0.0125, asym=0.05, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_to_s", center=0.796, dtheta_deg=-176.0, sigma=0.015, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("s_peak", center=0.860, dtheta_deg=+122.0, sigma=0.0056, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("s_belly", center=0.910, dtheta_deg=+138.0, sigma=0.015, asym=-0.10, c_tol=0.025, dt_tol=28.0),
            CurvatureLobe("s_foot_exit", center=0.948, dtheta_deg=+122.0, sigma=0.009, asym=0.16, c_tol=0.02, dt_tol=34.0),
            CurvatureLobe("exit_plume", center=0.980, dtheta_deg=+22.0, sigma=0.022, asym=-0.10, c_tol=0.015, dt_tol=26.0),
        ],
        meta={"slant_deg": slant, "topology": "editorial_scroll", "n_style": "smooth_ccw_retrace"},
    )

    def residuals(d: IntrinsicDuctus, ev: dict[str, np.ndarray]) -> list[float]:
        res = _core_letter_residuals(
            d, ev, xh=84.0, asc_h=186.0, asc_loop_w=46.0, d_bowl_w_frac=0.56,
            pitch_de=60.0, pitch_en=54.0, pitch_nn=40.0, pitch_ns=60.0, slant_deg=slant,
        )
        lb = {l.name: l for l in d.lobes}
        _, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        _, _, u_da = _local_extrema_y(ev, lb["d_asc_apex"].center - 0.035, lb["d_asc_apex"].center + 0.035, "min")
        _, _, u_dj = _local_extrema_y(ev, lb["d_to_e"].center - 0.025, lb["d_to_e"].center + 0.025, "max")
        x_stem_top, _, _ = _point_at_y_crossing(ev, u_da, u_dj, d_bb_y - 84.0)
        s_bx, _, _ = _local_extrema_y(ev, lb["s_belly"].center - 0.015, lb["s_belly"].center + 0.04, "max")
        x0, y0, _ = sample_at_u(ev, 0.0)
        res.append(((x0 - (x_stem_top - 2.0)) / 5.0))
        res.append(((y0 - (d_bb_y - 78.0)) / 5.0))
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((xe - (s_bx + 102.0)) / 14.0))
        res.append(((ye - (d_bb_y - 52.0)) / 12.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=340)


def build_c4_return_oval_frame() -> tuple[IntrinsicDuctus, dict]:
    """C4: Sweeping italic (48° slant) `dens` starting cleanly tucked at `d` bowl + tightened `s` belly closure + grand continuous return oval framing the word."""
    slant = 48.0
    base = IntrinsicDuctus(
        name="c4_return_oval_frame",
        theta0_deg=-152.0,
        length=2580.0,
        lobes=[
            CurvatureLobe("d_bowl_top", center=0.014, dtheta_deg=-84.0, sigma=0.011, asym=-0.10, c_tol=0.010, dt_tol=32.0),
            CurvatureLobe("d_bowl_bot", center=0.056, dtheta_deg=-178.0, sigma=0.011, asym=0.18, c_tol=0.02, dt_tol=26.0),
            CurvatureLobe("d_asc_apex", center=0.160, dtheta_deg=-184.0, sigma=0.012, asym=0.16, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.264, dtheta_deg=-176.0, sigma=0.012, asym=0.10, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.324, dtheta_deg=-184.0, sigma=0.012, asym=0.15, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.382, dtheta_deg=-180.0, sigma=0.012, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.432, dtheta_deg=+180.0, sigma=0.0105, asym=-0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_rebound", center=0.482, dtheta_deg=-180.0, sigma=0.0044, asym=0.0, c_tol=0.025, dt_tol=24.0, sig_lo=0.78, sig_hi=1.35),
            CurvatureLobe("n_arch2", center=0.532, dtheta_deg=+180.0, sigma=0.0105, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_to_s", center=0.584, dtheta_deg=-176.0, sigma=0.012, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("s_peak", center=0.634, dtheta_deg=+124.0, sigma=0.0048, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            # Stronger s_belly wrap (+142°) locks s cleanly at baseline before smooth S-dive into the return oval!
            CurvatureLobe("s_belly", center=0.678, dtheta_deg=+142.0, sigma=0.0125, asym=-0.10, c_tol=0.025, dt_tol=30.0),
            CurvatureLobe("return_dive", center=0.722, dtheta_deg=-38.0, sigma=0.019, asym=0.10, c_tol=0.025, dt_tol=34.0),
            CurvatureLobe("return_under", center=0.806, dtheta_deg=+36.0, sigma=0.052, asym=-0.12, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("return_left_turn", center=0.912, dtheta_deg=+132.0, sigma=0.038, asym=0.18, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("return_upper_tail", center=0.974, dtheta_deg=+34.0, sigma=0.028, asym=0.0, c_tol=0.02, dt_tol=26.0),
        ],
        meta={"slant_deg": slant, "topology": "return_oval_frame", "n_style": "smooth_ccw_retrace"},
    )

    def residuals(d: IntrinsicDuctus, ev: dict[str, np.ndarray]) -> list[float]:
        res = _core_letter_residuals(
            d, ev, xh=80.0, asc_h=174.0, asc_loop_w=26.0, d_bowl_w_frac=0.56,
            pitch_de=66.0, pitch_en=60.0, pitch_nn=45.0, pitch_ns=66.0, slant_deg=slant, s_close_left=True,
        )
        lb = {l.name: l for l in d.lobes}
        d_bb_x, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        _, _, u_da = _local_extrema_y(ev, lb["d_asc_apex"].center - 0.035, lb["d_asc_apex"].center + 0.035, "min")
        _, _, u_dj = _local_extrema_y(ev, lb["d_to_e"].center - 0.025, lb["d_to_e"].center + 0.025, "max")
        x_stem_top, _, _ = _point_at_y_crossing(ev, u_da, u_dj, d_bb_y - 80.0)
        x0, y0, _ = sample_at_u(ev, 0.0)
        res.append(((x0 - (x_stem_top - 2.0)) / 5.0))
        res.append(((y0 - (d_bb_y - 74.0)) / 5.0))
        ret_lx, _, _ = _local_extrema_x(ev, 0.85, 0.99, "min")
        _, ret_by, _ = _local_extrema_y(ev, 0.74, 0.90, "max")
        _, ym_mid, _ = sample_at_u(ev, 0.81)
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((ret_by - (d_bb_y + 44.0)) / 9.0))
        res.append(((ym_mid - (d_bb_y + 38.0)) / 9.0))
        res.append(((ret_lx - (d_bb_x - 86.0)) / 14.0))
        res.append(((xe - (d_bb_x + 12.0)) / 16.0))
        res.append(((ye - (d_bb_y - 134.0)) / 14.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=360)


def build_c5_ribbon_canopy_loop() -> tuple[IntrinsicDuctus, dict]:
    """C5: Lofty open crest into sculpted `d` bowl + single-sign CW jewel micro-loop `n` (zero curvature sign-flip!) + poised rightward sweep."""
    slant = 53.0
    base = IntrinsicDuctus(
        name="c5_ribbon_canopy_loop",
        theta0_deg=-150.0,
        length=2260.0,
        lobes=[
            CurvatureLobe("canopy_arch", center=0.076, dtheta_deg=-36.0, sigma=0.048, asym=-0.10, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_bowl_top", center=0.172, dtheta_deg=-74.0, sigma=0.0095, asym=-0.08, c_tol=0.03, dt_tol=34.0),
            CurvatureLobe("d_bowl_bot", center=0.216, dtheta_deg=-176.0, sigma=0.0115, asym=0.16, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_asc_apex", center=0.324, dtheta_deg=-182.0, sigma=0.014, asym=0.14, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.436, dtheta_deg=-176.0, sigma=0.014, asym=0.10, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.502, dtheta_deg=-184.0, sigma=0.013, asym=0.14, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.562, dtheta_deg=-180.0, sigma=0.014, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.614, dtheta_deg=+178.0, sigma=0.0115, asym=-0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_rebound", center=0.672, dtheta_deg=+182.0, sigma=0.0068, asym=0.06, c_tol=0.025, dt_tol=24.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("n_arch2", center=0.734, dtheta_deg=+180.0, sigma=0.0115, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_to_s", center=0.792, dtheta_deg=-176.0, sigma=0.014, asym=0.06, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("s_peak", center=0.848, dtheta_deg=+124.0, sigma=0.0052, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("s_belly", center=0.896, dtheta_deg=+138.0, sigma=0.014, asym=-0.10, c_tol=0.025, dt_tol=28.0),
            CurvatureLobe("s_foot_exit", center=0.938, dtheta_deg=+126.0, sigma=0.0095, asym=0.16, c_tol=0.02, dt_tol=34.0),
            CurvatureLobe("exit_plume", center=0.976, dtheta_deg=-18.0, sigma=0.024, asym=0.0, c_tol=0.015, dt_tol=26.0),
        ],
        meta={"slant_deg": slant, "topology": "ribbon_canopy_loop", "n_style": "cw_ribbon_foot_loop"},
    )

    def residuals(d: IntrinsicDuctus, ev: dict[str, np.ndarray]) -> list[float]:
        res = _core_letter_residuals(
            d, ev, xh=82.0, asc_h=178.0, asc_loop_w=30.0, d_bowl_w_frac=0.52,
            pitch_de=64.0, pitch_en=58.0, pitch_nn=46.0, pitch_ns=64.0, slant_deg=slant, n_ribbon_loop=True,
        )
        lb = {l.name: l for l in d.lobes}
        _, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        s_bx, _, _ = _local_extrema_y(ev, lb["s_belly"].center - 0.015, lb["s_belly"].center + 0.04, "max")
        x0, y0, _ = sample_at_u(ev, 0.0)
        _, can_ty, _ = _local_extrema_y(ev, 0.0, lb["d_bowl_top"].center, "min")
        # Lofty open crest clearing top of s generously!
        res.append(((x0 - (s_bx + 12.0)) / 18.0))
        res.append(((y0 - (d_bb_y - 134.0)) / 12.0))
        res.append(((can_ty - (d_bb_y - 166.0)) / 12.0))
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((xe - (s_bx + 98.0)) / 14.0))
        res.append(((ye - (d_bb_y - 26.0)) / 12.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=360)


def build_all_candidates() -> list[tuple[str, IntrinsicDuctus, dict]]:
    builders = [
        ("C1 — Canopy Crown", build_c1_canopy_crown),
        ("C2 — Whorl & Under-Blade", build_c2_whorl_underblade),
        ("C3 — Editorial Scroll", build_c3_editorial_scroll),
        ("C4 — Return Oval Frame", build_c4_return_oval_frame),
        ("C5 — Ribbon-Foot Canopy", build_c5_ribbon_canopy_loop),
    ]
    out = []
    for label, fn in builders:
        ductus, opt_info = fn()
        out.append((label, ductus, opt_info))
    return out


def main() -> None:
    candidates = build_all_candidates()
    results = []
    for label, ductus, opt_info in candidates:
        spec, diag = ductus_to_intrinsic_spine_spec(ductus, pad=36.0)
        ev_sp = evaluate_intrinsic_spine_spec(spec)
        results.append((label, ductus, spec, ev_sp, diag, opt_info))
        print(
            f"{label:28s} | cost={opt_info['cost']:8.3f} | "
            f"canvas={diag['canvas_w']}x{diag['canvas_h']} | "
            f"R_min={diag['min_radius_of_curv_px']:5.2f}px | "
            f"bspline_xy_err={diag['bspline_max_xy_err_px']:.4f}px | "
            f"N={diag['n_eval_samples']}"
        )

    fig = plt.figure(figsize=(18, 22), facecolor="#fdfdfc")
    gs = fig.add_gridspec(len(results), 2, width_ratios=[2.3, 1.0], hspace=0.32, wspace=0.18)

    for row, (label, ductus, spec, ev_sp, diag, opt_info) in enumerate(results):
        ax_xy = fig.add_subplot(gs[row, 0])
        ax_k = fig.add_subplot(gs[row, 1])

        xy = ev_sp["xy"]
        u = ev_sp["u"]
        kn = ev_sp["kappa_norm"]

        ax_xy.set_facecolor("#fdfdfc")
        ax_xy.plot(xy[:, 0], xy[:, 1], color="#141414", linewidth=2.1, solid_capstyle="round", solid_joinstyle="round")
        ax_xy.scatter([xy[0, 0]], [xy[0, 1]], color="#1b7f4c", s=26, zorder=5)
        ax_xy.scatter([xy[-1, 0]], [xy[-1, 1]], color="#c93b2b", s=26, zorder=5)
        u_nreb = _find_lobe(ductus, "n_rebound").center
        x_nr, y_nr, _ = sample_at_u(ev_sp, u_nreb)
        ax_xy.scatter([x_nr], [y_nr], facecolors="none", edgecolors="#2563eb", s=95, linewidths=1.4, zorder=6)

        ax_xy.invert_yaxis()
        ax_xy.set_aspect("equal", adjustable="box")
        ax_xy.set_title(
            f"{label}  (slant={ductus.meta['slant_deg']:.0f}°, R_min={diag['min_radius_of_curv_px']:.1f}px, "
            f"B-spline err={diag['bspline_max_xy_err_px']:.4f}px, {ductus.meta['n_style']})",
            fontsize=11,
            fontweight="bold",
            color="#141414",
            loc="left",
            pad=6,
        )
        ax_xy.grid(True, color="#e8e8e4", linewidth=0.5)
        ax_xy.tick_params(labelsize=8, colors="#666664")

        ax_k.set_facecolor("#fdfdfc")
        ax_k.axhline(0.0, color="#c8c8c4", linewidth=0.8)
        ax_k.plot(u, kn, color="#141414", linewidth=1.3)
        ax_k.axvline(u_nreb, color="#2563eb", linestyle="--", linewidth=1.0, alpha=0.75)
        ax_k.set_title("Signed curvature κ_norm(u) — blue = n_rebound", fontsize=9.5, color="#333332", loc="left")
        ax_k.set_xlabel("u (normalized arclength)", fontsize=8, color="#555554")
        ax_k.tick_params(labelsize=8, colors="#666664")
        ax_k.grid(True, color="#ecece8", linewidth=0.5)

    fig.suptitle(
        "Stage 1 (Iteration 4): Final Unweighted First-Class Intrinsic-Curvature Spines — Constant-Width Centrelines & κ(u)",
        fontsize=13.5,
        fontweight="bold",
        color="#141414",
        y=0.992,
    )
    out_png = OUT_DIR / "stage1_iter4_unweighted.png"
    fig.savefig(out_png, dpi=160, bbox_inches="tight", facecolor="#fdfdfc")
    plt.close(fig)
    print(f"Saved Stage 1 Iter 4 sheet -> {out_png}")


if __name__ == "__main__":
    main()
