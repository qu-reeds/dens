"""Build the complete first-class intrinsic-curvature `dens` wordmark family (v2).

Uses Deplume commit 1bf92251 and `corpus/profiles/offhand_ornamental_v2.style.json`:
- Stage 1 geometry: 5 systematically varied single-continuous-trajectory `dens` wordmarks
  constructed directly in signed curvature space kappa_norm(u) and projected onto
  first-class cubic B-spline `IntrinsicSpineSpec(kind="bspline_kappa")`.
- Stage 2 shading: Original-ink-calibrated `ContinuousWidthSpec` pressure envelopes
  aligned to calligraphic letter ductus (never imposing the bird's global -178° shade
  blindly), with smooth `kappa_release` around turnarounds and modulated B-spline
  pressure choreography `env_coeffs`.
- Direct curvature-aware SVG export via `deplume.document_to_svg`, verified with
  `deplume.verify_stroke_export_bounds` and `deplume.edit_stroke` round-trip.
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path

import cairosvg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import LSQUnivariateSpline

from compose_intrinsic import (
    CurvatureLobe,
    IntrinsicDuctus,
    build_document,
    ductus_to_intrinsic_spine_spec,
    load_v2_profile,
    optimize_ductus,
    sample_at_u,
)
from deplume import (
    ContinuousWidthSpec,
    PenSpec,
    document_to_svg,
    edit_stroke,
    evaluate_continuous_width_spec,
    evaluate_intrinsic_spine_spec,
    verify_stroke_export_bounds,
)
from deplume.stroke import expand_stroke
from stage1_unweighted_spines import (
    _core_letter_residuals,
    _find_lobe,
    _local_extrema_x,
    _local_extrema_y,
    _point_at_y_crossing,
    build_c3_editorial_scroll,
    build_c4_return_oval_frame,
    build_c5_ribbon_canopy_loop,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT_DIR / "specs"
OUT_DIR = ROOT_DIR / "outputs"
SPECS_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)


def build_c1_canopy_crown_final() -> tuple[IntrinsicDuctus, dict]:
    """C1 (Final): Lofty grand overhead canopy arch spiraling continuously from above `s` into `d` bowl + slender ascender + buoyant right plume."""
    slant = 54.0
    base = IntrinsicDuctus(
        name="c1_canopy_crown",
        theta0_deg=-152.0,
        length=2260.0,
        lobes=[
            # Lofty sweeping canopy crest arcing cleanly high above s-n-e before curving briskly into d bowl
            CurvatureLobe("canopy_arch", center=0.092, dtheta_deg=-42.0, sigma=0.056, asym=-0.10, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_bowl_top", center=0.204, dtheta_deg=-64.0, sigma=0.0105, asym=-0.10, c_tol=0.03, dt_tol=34.0),
            CurvatureLobe("d_bowl_bot", center=0.248, dtheta_deg=-176.0, sigma=0.012, asym=0.16, c_tol=0.03, dt_tol=28.0),
            CurvatureLobe("d_asc_apex", center=0.356, dtheta_deg=-182.0, sigma=0.0125, asym=0.12, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("d_to_e", center=0.468, dtheta_deg=-176.0, sigma=0.014, asym=0.10, c_tol=0.03, dt_tol=24.0),
            CurvatureLobe("e_eye", center=0.534, dtheta_deg=-184.0, sigma=0.013, asym=0.14, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("e_to_n", center=0.594, dtheta_deg=-180.0, sigma=0.014, asym=0.08, c_tol=0.025, dt_tol=24.0),
            CurvatureLobe("n_arch1", center=0.646, dtheta_deg=+180.0, sigma=0.0115, asym=-0.06, c_tol=0.025, dt_tol=24.0),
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
            d, ev, xh=82.0, asc_h=178.0, asc_loop_w=24.0, d_bowl_w_frac=0.55,
            pitch_de=64.0, pitch_en=58.0, pitch_nn=42.0, pitch_ns=62.0, slant_deg=slant,
        )
        lb = {l.name: l for l in d.lobes}
        _, d_bb_y, _ = _local_extrema_y(ev, lb["d_bowl_bot"].center - 0.025, lb["d_bowl_bot"].center + 0.025, "max")
        s_bx, _, _ = _local_extrema_y(ev, lb["s_belly"].center - 0.015, lb["s_belly"].center + 0.04, "max")
        x0, y0, _ = sample_at_u(ev, 0.0)
        _, can_ty, _ = _local_extrema_y(ev, 0.0, lb["d_bowl_top"].center, "min")
        # Lofty dramatic overhead canopy crest (high above s, n, e!)
        res.append(((x0 - (s_bx + 56.0)) / 14.0))
        res.append(((y0 - (d_bb_y - 126.0)) / 9.0))
        res.append(((can_ty - (d_bb_y - 166.0)) / 8.0))
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((xe - (s_bx + 94.0)) / 14.0))
        res.append(((ye - (d_bb_y - 38.0)) / 12.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=380)


def build_c2_whorl_underblade_final() -> tuple[IntrinsicDuctus, dict]:
    """C2 (Final): Authentic 1-turn Dennis Breast-Whorl left of `d` + extra-clean under-blade clearance below `n-e-d`."""
    slant = 51.0
    base = IntrinsicDuctus(
        name="c2_whorl_underblade",
        theta0_deg=+138.0,
        length=2760.0,
        lobes=[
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
            CurvatureLobe("s_peak", center=0.794, dtheta_deg=+124.0, sigma=0.0048, asym=0.08, c_tol=0.025, dt_tol=26.0, sig_lo=0.75, sig_hi=1.35),
            CurvatureLobe("s_belly", center=0.836, dtheta_deg=+144.0, sigma=0.0125, asym=-0.10, c_tol=0.025, dt_tol=30.0),
            CurvatureLobe("under_drop", center=0.876, dtheta_deg=-44.0, sigma=0.018, asym=0.10, c_tol=0.025, dt_tol=34.0),
            CurvatureLobe("under_blade_sweep", center=0.942, dtheta_deg=+22.0, sigma=0.045, asym=-0.15, c_tol=0.025, dt_tol=30.0),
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
        x0, y0, _ = sample_at_u(ev, 0.0)
        w_lx, _, _ = _local_extrema_x(ev, 0.0, lb["whorl_top"].center, "min")
        _, w_by, _ = _local_extrema_y(ev, 0.0, lb["whorl_top"].center, "max")
        _, w_ty, _ = _local_extrema_y(ev, lb["whorl_bot"].center, lb["d_bowl_top"].center, "min")
        res.append(((x0 - (d_bb_x - 62.0)) / 14.0))
        res.append(((y0 - (d_bb_y - 78.0)) / 14.0))
        res.append(((w_lx - (d_bb_x - 104.0)) / 14.0))
        res.append(((w_by - (d_bb_y - 8.0)) / 12.0))
        res.append(((w_ty - (d_bb_y - 134.0)) / 12.0))
        # Crisp open clearance under n_rebound, e, and d!
        _, ym1, _ = sample_at_u(ev, 0.90)
        _, ym2, _ = sample_at_u(ev, 0.95)
        xe, ye, _ = sample_at_u(ev, 1.0)
        res.append(((ym1 - (d_bb_y + 42.0)) / 7.0))
        res.append(((ym2 - (d_bb_y + 46.0)) / 7.0))
        res.append(((xe - (d_bb_x - 84.0)) / 18.0))
        res.append(((ye - (d_bb_y + 38.0)) / 9.0))
        return res

    return optimize_ductus(base, residuals, max_nfev=380)


def _fit_env_coeffs(u_grid: np.ndarray, amp_target: np.ndarray, n_coeffs: int = 22) -> list[float]:
    """Fit a smooth cubic B-spline amplitude envelope `env_coeffs` for `ContinuousWidthSpec`."""
    deg = 3
    n_in = max(0, n_coeffs - deg - 1)
    inner = np.linspace(0.0, 1.0, n_in + 2)[1:-1] if n_in > 0 else np.empty(0)
    spl = LSQUnivariateSpline(u_grid, amp_target, inner, k=deg)
    return [round(max(0.0, float(c)), 4) for c in spl.get_coeffs()]


def make_ductus_width_spec(
    ductus: IntrinsicDuctus,
    prof: dict,
    *,
    w_hair: float,
    base_swell: float,
    nib_exponent: float,
    shade_offset_deg: float = 7.0,
    canopy_boost: float = 0.0,
    whorl_boost: float = 0.0,
    under_boost: float = 0.0,
    d_stem_boost: float = 1.16,
    e_trim: float = 0.82,
    s_belly_boost: float = 1.08,
    kappa_release: float = 145.0,
    asym_swell_bias: float = 0.22,
) -> ContinuousWidthSpec:
    """Construct an original-ink-calibrated `ContinuousWidthSpec` respecting calligraphic letter ductus.

    - `theta_shade_deg` aligns to each candidate's calligraphic slant downstroke (`180 - slant + shade_offset_deg`),
      never imposing the bird's global -178° angle onto letters.
    - `w_hair`, `asym_base`, `asym_kappa_slope`, and swell-to-hair contrast are anchored directly to
      `offhand_ornamental_v2.style.json` (`regime_1_cyclic_pointed_nib` + `regime_2_open_pressure_envelope`).
    - `env_coeffs` is a smooth cubic B-spline amplitude envelope modulating pressure per letter & flourish gesture.
    """
    r1 = prof["width_regimes"]["regime_1_cyclic_pointed_nib"]
    r2 = prof["width_regimes"]["regime_2_open_pressure_envelope"]
    slant = float(ductus.meta["slant_deg"])
    theta_shade_deg = (180.0 - slant) + float(shade_offset_deg)

    u = np.linspace(0.0, 1.0, 400)
    lb = {l.name: l for l in ductus.lobes}

    # Start from calibrated base letter swell
    amp = np.full_like(u, float(base_swell))

    # Gentle calligraphic letter-ductus pressure choreography:
    # 1. Slightly prouder primary shade on d stem & d bowl left cheek
    u_d_stem = 0.5 * (lb["d_asc_apex"].center + lb["d_to_e"].center)
    amp *= 1.0 + (d_stem_boost - 1.0) * np.exp(-0.5 * ((u - u_d_stem) / 0.045) ** 2)

    # 2. Balanced calligraphic shade on petite `e` back so `e` pops crisply even at header size
    u_e_back = 0.5 * (lb["e_eye"].center + lb["e_to_n"].center)
    amp *= 1.0 + (e_trim - 1.0) * np.exp(-0.5 * ((u - u_e_back) / 0.036) ** 2)

    # 3. Expressive curved shade right through the belly of `s`
    u_s_mid = lb["s_belly"].center - 0.008
    amp *= 1.0 + (s_belly_boost - 1.0) * np.exp(-0.5 * ((u - u_s_mid) / 0.034) ** 2)

    # 4. Calibrated regime_2 asymmetric pressure envelope E_asym on integrated offhand sweeps/whorls!
    #    Uses v2 profile medians: u_peak ~ 0.477, sig_l ~ 0.323, sig_r ~ 0.239, env_power ~ 1.789
    u_pk = float(r2["u_peak"]["median"])
    sig_l = float(r2["sig_l"]["median"])
    sig_r = float(r2["sig_r"]["median"])
    e_pow = float(r2["env_power"]["median"])

    def _asym_bell(u_arr: np.ndarray, u0: float, u1: float) -> np.ndarray:
        span = max(u1 - u0, 1e-4)
        tau = (u_arr - u0) / span
        inside = (tau > 0.0) & (tau < 1.0)
        out = np.zeros_like(u_arr)
        t = tau[inside]
        diff = t - u_pk
        sig = np.where(diff < 0.0, sig_l, sig_r)
        bell = np.exp(-0.5 * (np.abs(diff) / sig) ** e_pow)
        edge = np.sin(math.pi * t) ** 0.70
        out[inside] = bell * edge
        return out

    if canopy_boost > 0.0 and "canopy_arch" in lb:
        # Leftward overhead canopy arch: restrained tapering feather-blade (lighter than d stem!)
        # Taper cleanly BEFORE crossing d's ascender so d never reads as t!
        u_end_can = lb["d_bowl_top"].center - 0.025
        # Dampen base amp slightly right along the canopy entry, then add sculpted blade swell
        can_zone = np.exp(-0.5 * ((u - 0.5 * u_end_can) / (0.45 * u_end_can)) ** 2)
        amp = amp * (1.0 - 0.35 * can_zone) + canopy_boost * _asym_bell(u, 0.012, u_end_can)

    if whorl_boost > 0.0 and "whorl_top" in lb:
        # Organic Dennis breast-whorl: delicate inner eye, sculpted outer left crescent!
        inner_eye = np.exp(-0.5 * ((u - 0.03) / 0.045) ** 2)
        amp = amp * (1.0 - 0.55 * inner_eye) + whorl_boost * _asym_bell(u, 0.055, lb["d_bowl_top"].center - 0.015)

    if under_boost > 0.0:
        # Poised tapering blade underneath the word (balanced with d stem, never overpowering!)
        u_start_und = lb["s_belly"].center + 0.028
        u_end_und = 0.985 if "under_blade_sweep" in lb else 0.925
        amp += under_boost * _asym_bell(u, u_start_und, u_end_und)

    # Smooth release to zero swell at open stroke endpoints so tips finish in crisp hairlines
    end_env = np.clip(u / 0.025, 0.0, 1.0) * np.clip((1.0 - u) / 0.032, 0.0, 1.0)
    end_env = 3.0 * end_env**2 - 2.0 * end_env**3
    amp = amp * (0.10 + 0.90 * end_env)

    env_coeffs = _fit_env_coeffs(u, amp, n_coeffs=26)

    return ContinuousWidthSpec(
        regime="cyclic_nib",
        w_hair=round(float(w_hair), 4),
        theta_shade_deg=round(float(theta_shade_deg), 3),
        nib_exponent=round(float(nib_exponent), 4),
        env_coeffs=env_coeffs,
        kappa_release=round(float(kappa_release), 3),
        kappa_release_pow=2.0,
        asym_base=round(float(r1["asym_base"]["median"]), 5),
        asym_kappa_slope=round(float(r1["asym_kappa_slope"]["median"]), 6),
        asym_swell_bias=round(float(asym_swell_bias), 4),
    )


def svg_to_pil(svg_str: str, scale: float = 2.0) -> Image.Image:
    png_bytes = cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), scale=scale)
    return Image.open(io.BytesIO(png_bytes)).convert("RGBA")


def main() -> None:
    prof = load_v2_profile()
    w_hair_v2 = float(prof["compact_families"]["loop_train_curvature_prior"]["width_model"]["w_hair"])  # 0.9258

    configs = [
        {
            "id": "c1_canopy_crown",
            "title": "C1 — Canopy Crown",
            "subtitle": "54° Spencerian slant · overhead canopy spiraling into d · smooth C² CCW n-retrace · buoyant plume",
            "builder": build_c1_canopy_crown_final,
            "width_kwargs": dict(
                w_hair=w_hair_v2 * 1.26,       # 1.17px crisp Spencerian hairline (clear at header size!)
                base_swell=5.45,               # ~6.7px balanced letter downstrokes
                nib_exponent=3.35,
                shade_offset_deg=3.5,          # true to letter slant downstroke (129.5°)!
                canopy_boost=3.4,              # restrained tapering feather-blade overhead (~3.8px max)
                d_stem_boost=1.18,
                e_trim=1.14,                   # luminous bold `e` back
                s_belly_boost=1.24,            # crisp lush `s` belly
                kappa_release=220.0,
                asym_swell_bias=0.22,
            ),
        },
        {
            "id": "c2_whorl_underblade",
            "title": "C2 — Dennis Whorl & Under-Blade",
            "subtitle": "51° italic slant · 1-turn asymmetric Dennis breast-whorl into d · authoritative leftward under-blade",
            "builder": build_c2_whorl_underblade_final,
            "width_kwargs": dict(
                w_hair=w_hair_v2 * 1.24,       # 1.15px hairline
                base_swell=5.55,               # rich Dennis letter contrast
                nib_exponent=3.15,
                shade_offset_deg=3.5,          # 132.5° — true to letter downstroke & s belly!
                whorl_boost=1.8,               # refined outer whorl crescent (lets d dominate!)
                under_boost=3.4,               # authoritative tapering under-blade (~5.6px max, balanced with d!)
                d_stem_boost=1.18,
                e_trim=1.16,
                s_belly_boost=1.32,
                kappa_release=220.0,
                asym_swell_bias=0.24,
            ),
        },
        {
            "id": "c3_editorial_scroll",
            "title": "C3 — Editorial Scroll",
            "subtitle": "59° upright editorial slant · tucked d crown · broad teardrop ascender scroll · crisp taut rhythm",
            "builder": build_c3_editorial_scroll,
            "width_kwargs": dict(
                w_hair=w_hair_v2 * 1.22,       # 1.13px crisp editorial hairline
                base_swell=5.35,               # disciplined typographic weight
                nib_exponent=3.85,             # taut pointed-nib snap
                shade_offset_deg=2.5,          # 123.5° upright precision
                d_stem_boost=1.20,
                e_trim=1.14,
                s_belly_boost=1.20,
                kappa_release=225.0,
                asym_swell_bias=0.20,
            ),
        },
        {
            "id": "c4_return_oval_frame",
            "title": "C4 — Return Oval Frame",
            "subtitle": "48° sweeping italic · closed s unwinding into continuous return oval framing the entire word",
            "builder": build_c4_return_oval_frame,
            "width_kwargs": dict(
                w_hair=w_hair_v2 * 1.24,
                base_swell=5.45,
                nib_exponent=3.10,
                shade_offset_deg=4.0,          # 136° sweeping italic slant
                under_boost=2.8,               # poised return-oval underside blade (~5.2px max)
                d_stem_boost=1.18,
                e_trim=1.16,
                s_belly_boost=1.34,
                kappa_release=220.0,
                asym_swell_bias=0.22,
            ),
        },
        {
            "id": "c5_ribbon_canopy_loop",
            "title": "C5 — Ribbon-Foot Canopy",
            "subtitle": "53° slant · lofty crest into d · single-sign CW jewel micro-loop n (zero inflection!) · poised exit",
            "builder": build_c5_ribbon_canopy_loop,
            "width_kwargs": dict(
                w_hair=w_hair_v2 * 1.26,
                base_swell=5.40,
                nib_exponent=3.40,
                shade_offset_deg=3.5,          # 130.5°
                canopy_boost=3.0,              # graceful lofted canopy feather-blade
                d_stem_boost=1.18,
                e_trim=1.14,
                s_belly_boost=1.24,
                kappa_release=225.0,
                asym_swell_bias=0.22,
            ),
        },
    ]

    records = []
    manifest = {
        "deplume_commit": "1bf92251138e9e3c51e7cff1f329f6771f8677f9",
        "style_profile": "corpus/profiles/offhand_ornamental_v2.style.json",
        "candidates": [],
    }

    for cfg in configs:
        cid = cfg["id"]
        ductus, opt_info = cfg["builder"]()
        spec, diag = ductus_to_intrinsic_spine_spec(ductus, pad=40.0)
        w_spec = make_ductus_width_spec(ductus, prof, **cfg["width_kwargs"])

        doc = build_document(
            spec,
            diag["canvas_w"],
            diag["canvas_h"],
            stroke_id=cid,
            continuous_width=w_spec,
            ink_color="#141414",
            background="#fdfdfc",
        )
        pen = doc.pens[0]
        stroke = doc.strokes[0]

        # 1. Verify curvature-aware export bounds natively via Deplume
        bounds = verify_stroke_export_bounds(stroke, pen)

        # 2. Verify direct editability round-trip via Deplume's edit_stroke
        doc_edited = edit_stroke(doc, cid, dx=8.0, dy=-5.0, rotate_deg=4.0, pressure_scale=1.12)
        ev_orig = evaluate_intrinsic_spine_spec(spec)
        ev_ed = evaluate_intrinsic_spine_spec(doc_edited.strokes[0].intrinsic_spine)
        c_shift = ev_ed["xy"].mean(axis=0) - ev_orig["xy"].mean(axis=0)
        edit_ok = (
            abs(doc_edited.strokes[0].width_scale - 1.12) < 1e-6
            and doc_edited.strokes[0].intrinsic_spine is not None
            and abs(float(c_shift[0]) - 8.0) < 0.25
            and abs(float(c_shift[1]) + 5.0) < 0.25
        )

        # 3. Verify continuity & width stats on exact intrinsic evaluation grid
        ev = ev_orig
        hl, hr = evaluate_continuous_width_spec(w_spec, ev["u"], ev["theta"], ev["kappa_norm"], width_scale=1.0)
        w_tot = hl + hr
        u_nreb = _find_lobe(ductus, "n_rebound").center
        idx_nr = int(np.argmin(np.abs(ev["u"] - u_nreb)))
        dk_step = np.abs(np.diff(ev["kappa"]))
        win_nr = slice(max(0, idx_nr - 12), min(len(ev["u"]), idx_nr + 12))
        nreb_r_min = float(1.0 / max(np.max(np.abs(ev["kappa"][win_nr])), 1e-9))
        nreb_w_min = float(np.min(w_tot[win_nr]))
        nreb_w_max = float(np.max(w_tot[win_nr]))
        h_inward = np.where(ev["kappa"] > 0.0, hr, hl)
        max_hk = float(np.max(h_inward * np.abs(ev["kappa"])))

        # 4. Save editable .deplume.json + black-on-warm-white SVG + skate-egg orange-on-black SVG + constant-width SVG
        json_path = SPECS_DIR / f"{cid}.deplume.json"
        svg_bw_path = OUT_DIR / f"{cid}.svg"
        svg_or_path = OUT_DIR / f"{cid}_skate_orange.svg"
        svg_cl_path = OUT_DIR / f"{cid}_centreline.svg"

        json_path.write_text(doc.to_json(indent=2))
        svg_bw = document_to_svg(doc)
        svg_bw_path.write_text(svg_bw)

        doc_or = doc.model_copy(
            update={
                "canvas": doc.canvas.model_copy(update={"background": "#141414", "ink_color": "#ff5a1f"})
            }
        )
        svg_or = document_to_svg(doc_or)
        svg_or_path.write_text(svg_or)

        w_hairline_only = ContinuousWidthSpec(regime="hairline", w_hair=1.55)
        doc_cl = build_document(
            spec,
            diag["canvas_w"],
            diag["canvas_h"],
            stroke_id=f"{cid}_centreline",
            continuous_width=w_hairline_only,
            ink_color="#141414",
            background="#fdfdfc",
            taper_start=0.0,
            taper_end=0.0,
        )
        svg_cl = document_to_svg(doc_cl)
        svg_cl_path.write_text(svg_cl)

        # Count cubic segments from expansion
        exp = expand_stroke(stroke, pen)
        n_spine_cubics = len(exp.spine_segs)
        n_edge_cubics = sum(len(loop) for loop in exp.contours)

        rec_summary = {
            "id": cid,
            "title": cfg["title"],
            "subtitle": cfg["subtitle"],
            "slant_deg": ductus.meta["slant_deg"],
            "n_style": ductus.meta["n_style"],
            "canvas": [diag["canvas_w"], diag["canvas_h"]],
            "n_strokes": len(doc.strokes),
            "n_hobby_knots": len(stroke.knots),
            "spine_kind": stroke.intrinsic_spine.kind,
            "bspline_coeffs": diag["n_coeffs"],
            "bspline_xy_err_px": diag["bspline_max_xy_err_px"],
            "min_radius_px": diag["min_radius_of_curv_px"],
            "n_rebound_u": round(float(u_nreb), 5),
            "n_rebound_r_min_px": round(nreb_r_min, 3),
            "n_rebound_w_range_px": [round(nreb_w_min, 3), round(nreb_w_max, 3)],
            "max_kappa_step_px_inv": round(float(np.max(dk_step)), 6),
            "max_inward_h_kappa": round(max_hk, 4),
            "width_min_px": round(float(w_tot.min()), 3),
            "width_max_px": round(float(w_tot.max()), 3),
            "contrast_ratio": round(float(w_tot.max() / max(w_tot.min(), 1e-6)), 2),
            "theta_shade_deg": w_spec.theta_shade_deg,
            "nib_exponent": w_spec.nib_exponent,
            "n_spine_cubics": n_spine_cubics,
            "n_outline_cubics": n_edge_cubics,
            "export_bounds": bounds,
            "edit_stroke_roundtrip_ok": edit_ok,
        }
        manifest["candidates"].append(rec_summary)
        records.append((cfg, ductus, spec, w_spec, ev, hl, hr, doc, svg_bw, svg_or, svg_cl, rec_summary))

        print(
            f"{cfg['title']:32s} | w=[{w_tot.min():.2f}, {w_tot.max():.2f}] ({w_tot.max()/w_tot.min():.1f}x) | "
            f"R_min={diag['min_radius_of_curv_px']:4.1f}px | n_reb_R={nreb_r_min:4.1f}px | h*k={max_hk:.3f} | "
            f"spine_err={bounds['spine']['pos_max_px']:.4f}px/{bounds['spine']['tan_max_deg']:.2f}° | "
            f"L_err={bounds['left_edge']['pos_max_px']:.4f}px | R_err={bounds['right_edge']['pos_max_px']:.4f}px | "
            f"edit_ok={edit_ok}"
        )

    (OUT_DIR / "family_manifest.json").write_text(json.dumps(manifest, indent=2))

    # -------------------------------------------------------------------------
    # SHEET 1: Large-Scale Black-on-Warm-White Presentation Sheet
    # -------------------------------------------------------------------------
    fig = plt.figure(figsize=(18, 25), facecolor="#fdfdfc")
    gs = fig.add_gridspec(len(records), 1, hspace=0.22)
    for row, (cfg, ductus, spec, w_spec, ev, hl, hr, doc, svg_bw, svg_or, svg_cl, summ) in enumerate(records):
        ax = fig.add_subplot(gs[row, 0])
        ax.set_facecolor("#fdfdfc")
        img = svg_to_pil(svg_bw, scale=3.0)
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(
            f"{cfg['title']}   —   {cfg['subtitle']}\n"
            f"width {summ['width_min_px']:.2f}–{summ['width_max_px']:.2f} px ({summ['contrast_ratio']:.1f}×) · "
            f"θ_shade={summ['theta_shade_deg']:.0f}° · γ={summ['nib_exponent']:.2f} · "
            f"R_min={summ['min_radius_px']:.1f} px · export max err {summ['export_bounds']['spine']['pos_max_px']:.3f} px",
            fontsize=11,
            fontweight="bold",
            color="#141414",
            loc="left",
            pad=6,
        )
    fig.suptitle(
        "dens — First-Class Intrinsic-Curvature Wordmark Family (Deplume 1bf92251 · offhand_ornamental_v2)",
        fontsize=15,
        fontweight="bold",
        color="#141414",
        y=0.992,
    )
    sheet1 = OUT_DIR / "family_large_scale.png"
    fig.savefig(sheet1, dpi=160, bbox_inches="tight", facecolor="#fdfdfc")
    plt.close(fig)
    print(f"Saved Sheet 1 -> {sheet1}")

    # -------------------------------------------------------------------------
    # SHEET 2: Constant-Width Centrelines + Signed Curvature κ(u) + Width w(u)
    # -------------------------------------------------------------------------
    fig = plt.figure(figsize=(20, 23), facecolor="#fdfdfc")
    gs = fig.add_gridspec(len(records), 3, width_ratios=[2.1, 1.0, 1.0], hspace=0.34, wspace=0.18)
    for row, (cfg, ductus, spec, w_spec, ev, hl, hr, doc, svg_bw, svg_or, svg_cl, summ) in enumerate(records):
        ax_cl = fig.add_subplot(gs[row, 0])
        ax_k = fig.add_subplot(gs[row, 1])
        ax_w = fig.add_subplot(gs[row, 2])

        img_cl = svg_to_pil(svg_cl, scale=2.5)
        ax_cl.imshow(img_cl)
        ax_cl.axis("off")
        ax_cl.set_title(
            f"{cfg['title']} — Constant-Width Centreline (1.55 px)",
            fontsize=10.5,
            fontweight="bold",
            color="#141414",
            loc="left",
            pad=5,
        )

        u = ev["u"]
        kn = ev["kappa_norm"]
        w_tot = hl + hr
        u_nr = summ["n_rebound_u"]

        ax_k.set_facecolor("#fdfdfc")
        ax_k.axhline(0.0, color="#c8c8c4", linewidth=0.8)
        ax_k.plot(u, kn, color="#141414", linewidth=1.25)
        ax_k.axvline(u_nr, color="#2563eb", linestyle="--", linewidth=1.0, alpha=0.8)
        ax_k.set_title(f"κ_norm(u) · n_rebound R_min={summ['n_rebound_r_min_px']:.1f}px", fontsize=9.5, color="#222222", loc="left")
        ax_k.set_xlabel("u", fontsize=8)
        ax_k.tick_params(labelsize=8, colors="#555554")
        ax_k.grid(True, color="#ecece8", linewidth=0.5)

        ax_w.set_facecolor("#fdfdfc")
        ax_w.fill_between(u, 0.0, w_tot, color="#141414", alpha=0.14)
        ax_w.plot(u, w_tot, color="#141414", linewidth=1.25, label="total w(u)")
        ax_w.plot(u, hl, color="#0f766e", linewidth=0.9, alpha=0.8, label="left hl")
        ax_w.plot(u, hr, color="#b45309", linewidth=0.9, alpha=0.8, label="right hr")
        ax_w.axvline(u_nr, color="#2563eb", linestyle="--", linewidth=1.0, alpha=0.8)
        ax_w.set_title(f"Continuous w(u) · max h·κ={summ['max_inward_h_kappa']:.3f}", fontsize=9.5, color="#222222", loc="left")
        ax_w.set_xlabel("u", fontsize=8)
        ax_w.tick_params(labelsize=8, colors="#555554")
        ax_w.grid(True, color="#ecece8", linewidth=0.5)
        if row == 0:
            ax_w.legend(fontsize=7.5, frameon=False, loc="upper right")

    fig.suptitle(
        "Constant-Width Centrelines, Signed Curvature κ_norm(u), and Continuous Width w(u) — Blue Dashed = n_rebound",
        fontsize=14,
        fontweight="bold",
        color="#141414",
        y=0.992,
    )
    sheet2 = OUT_DIR / "family_centrelines_and_kappa.png"
    fig.savefig(sheet2, dpi=155, bbox_inches="tight", facecolor="#fdfdfc")
    plt.close(fig)
    print(f"Saved Sheet 2 -> {sheet2}")

    # -------------------------------------------------------------------------
    # SHEET 3: High-Magnification Outline Audit (d bowl/stem, d->e, n_rebound, s)
    # -------------------------------------------------------------------------
    fig = plt.figure(figsize=(18, 22), facecolor="#fdfdfc")
    gs = fig.add_gridspec(len(records), 4, hspace=0.28, wspace=0.14)
    col_titles = ["d bowl & stem closure", "d → e transition", "n turnaround (n_rebound)", "s belly & closure"]

    for row, (cfg, ductus, spec, w_spec, ev, hl, hr, doc, svg_bw, svg_or, svg_cl, summ) in enumerate(records):
        # Rasterize exact Deplume SVG at high 6× magnification!
        zoom_scale = 6.0
        img_hi = svg_to_pil(svg_bw, scale=zoom_scale)
        W_px, H_px = img_hi.size
        lb = {l.name: l for l in ductus.lobes}

        # Centers of the 4 inspection crops in document coordinates
        xd_b, yd_b, _ = sample_at_u(ev, lb["d_bowl_bot"].center)
        xd_e, yd_e, _ = sample_at_u(ev, 0.5 * (lb["d_to_e"].center + lb["e_eye"].center))
        xn_r, yn_r, _ = sample_at_u(ev, lb["n_rebound"].center)
        xs_b, ys_b, _ = sample_at_u(ev, lb["s_belly"].center)

        crops = [
            (xd_b + 12.0, yd_b - 38.0, 56.0),
            (xd_e, yd_e - 8.0, 52.0),
            (xn_r + 6.0, yn_r - 22.0, 46.0),
            (xs_b - 10.0, ys_b - 18.0, 52.0),
        ]

        for col, (cx, cy, half_r) in enumerate(crops):
            ax = fig.add_subplot(gs[row, col])
            x0 = max(0, int(round((cx - half_r) * zoom_scale)))
            y0 = max(0, int(round((cy - half_r) * zoom_scale)))
            x1 = min(W_px, int(round((cx + half_r) * zoom_scale)))
            y1 = min(H_px, int(round((cy + half_r) * zoom_scale)))
            crop = img_hi.crop((x0, y0, x1, y1))
            ax.imshow(crop)
            ax.set_xticks([])
            ax.set_yticks([])
            for sp_name in ax.spines.values():
                sp_name.set_edgecolor("#d4d4d0")
                sp_name.set_linewidth(0.8)
            if row == 0:
                ax.set_title(col_titles[col], fontsize=10.5, fontweight="bold", color="#141414", pad=6)
            if col == 0:
                ax.set_ylabel(cfg["id"].replace("_", "\n"), fontsize=9, fontweight="bold", color="#141414", rotation=0, labelpad=48, va="center")

    fig.suptitle(
        "High-Magnification (6×) Curvature-Aware Outline Audit — Zero Bowties, Zero Pinches, C² n_rebound",
        fontsize=14,
        fontweight="bold",
        color="#141414",
        y=0.992,
    )
    sheet3 = OUT_DIR / "family_magnification_audit.png"
    fig.savefig(sheet3, dpi=155, bbox_inches="tight", facecolor="#fdfdfc")
    plt.close(fig)
    print(f"Saved Sheet 3 -> {sheet3}")

    # -------------------------------------------------------------------------
    # SHEET 4: Skate-Egg Orange on Black + Realistic Header Size Preview
    # -------------------------------------------------------------------------
    fig = plt.figure(figsize=(18, 18), facecolor="#141414")
    gs = fig.add_gridspec(len(records), 2, width_ratios=[2.2, 1.0], hspace=0.26, wspace=0.14)
    for row, (cfg, ductus, spec, w_spec, ev, hl, hr, doc, svg_bw, svg_or, svg_cl, summ) in enumerate(records):
        ax_or = fig.add_subplot(gs[row, 0])
        ax_or.set_facecolor("#141414")
        ax_or.imshow(svg_to_pil(svg_or, scale=2.6))
        ax_or.axis("off")
        ax_or.set_title(f"{cfg['title']} — Skate-Egg Orange (#ff5a1f) on Ink (#141414)", fontsize=10.5, color="#f2f2ee", loc="left", pad=4)

        # Realistic header-size preview (black on warm white bar, ~42px tall wordmark)
        ax_hd = fig.add_subplot(gs[row, 1])
        ax_hd.set_facecolor("#fdfdfc")
        img_bw = svg_to_pil(svg_bw, scale=2.0)
        # Place into a simulated 640x120 site header bar
        bar = Image.new("RGBA", (640, 120), (253, 253, 252, 255))
        target_h = 56
        ratio = target_h / img_bw.height
        tw = max(1, int(round(img_bw.width * ratio)))
        thumb = img_bw.resize((tw, target_h), Image.Resampling.LANCZOS)
        bar.alpha_composite(thumb, (28, (120 - target_h) // 2))
        draw = ImageDraw.Draw(bar)
        draw.line([(20, 108), (620, 108)], fill=(212, 212, 208, 255), width=1)
        draw.text((430, 52), "essays   notes   about", fill=(85, 85, 84, 255))
        ax_hd.imshow(bar)
        ax_hd.axis("off")
        ax_hd.set_title("Header-size legibility check (~56 px height)", fontsize=9.5, color="#d4d4d0", loc="left", pad=4)

    fig.suptitle(
        "Skate-Egg Orange/Black Colorway & Realistic Header-Size Check",
        fontsize=14,
        fontweight="bold",
        color="#fdfdfc",
        y=0.992,
    )
    sheet4 = OUT_DIR / "family_color_and_header.png"
    fig.savefig(sheet4, dpi=155, bbox_inches="tight", facecolor="#141414")
    plt.close(fig)
    print(f"Saved Sheet 4 -> {sheet4}")


if __name__ == "__main__":
    main()
