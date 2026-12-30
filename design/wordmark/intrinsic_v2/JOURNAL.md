# `dens` Wordmark — First-Class Intrinsic-Curvature Family (`intrinsic_v2`)

**Deplume checkpoint:** `1bf92251138e9e3c51e7cff1f329f6771f8677f9` (`research/contour-first`)  
**Style profile:** `corpus/profiles/offhand_ornamental_v2.style.json` (`deplume.style_profile.v2`)  
**Branch:** `design/dens-wordmark` (`master` and `docs/site/` untouched)

---

## 1. Architectural Shift: Intrinsic Curvature First, Zero Hobby Refits

Earlier iterations under `design/wordmark/` (point-plotted Hobby splines) and `design/wordmark/offhand_family/` (elliptical primitives stitched with Hobby knots) suffered from three structural limits:
1. Rigid elliptical letter counters with flat shoulder transitions.
2. Curvature discontinuities across welded segment seams — most noticeably at `n_rebound`, where two primitives met at a Hobby knot.
3. Coarse global width resampling and global shade directions borrowed from horizontal bird motifs rather than calligraphic letter ductus.

This rework discards point-only Hobby construction entirely. Every candidate in `intrinsic_v2` is **one continuous open `StrokeSpec`** (`knots=[]`, `closed=False`) represented natively as:
- **First-class `IntrinsicSpineSpec(kind="bspline_kappa", degree=3)`** with adaptive interior knots (~140 knots, 144 B-spline coefficients, `sample_density_per_turn=240`, evaluated at `N=2800` samples via exact analytic B-spline antiderivative $\theta(u)$). Because $\kappa_{\text{norm}}(u)$ is a cubic B-spline ($C^2$), the integrated planar curve $(x(u), y(u))$ is **$C^4$ smooth everywhere** with exact $\Delta\kappa = 0$ across every transition — including `n_rebound`, `d → e`, `e → n`, and `n → s`.
- **First-class `ContinuousWidthSpec(regime="cyclic_nib")`** evaluated directly on all 2800 spine samples (zero `width_profile` resampling cap), with a 26-coefficient cubic B-spline pressure envelope `env_coeffs` and smooth curvature release `kappa_release`.
- **Direct curvature-aware cubic export** via `deplume.document_to_svg` (`fill-rule="nonzero"` for open strokes), audited directly by `deplume.verify_stroke_export_bounds`.

---

## 2. Stage 1 — Unweighted Geometry & Iterative Refinement

Each wordmark was constructed first as an **unweighted constant-width centreline** composed directly in signed curvature space $\kappa_{\text{norm}}(u)$ from $C^\infty$ smooth asymmetric curvature lobes:
$$\phi_j(u) \propto \exp\!\left(-\frac{1}{2}\left(\frac{u - c_j}{\sigma_j \big(1 + \alpha_j \tanh((u - c_j)/\sigma_j)\big)}\right)^2\right)$$
with exact integrated turning angles $\Delta\theta_j$, organic teardrop asymmetry $\alpha_j$ drawn from `whorl_curvature_prior` (`amp1_teardrop_asym = 0.383`, `amp2_organic_elong = 0.947`), and turnaround sharpness anchored to `loop_train_curvature_prior` (`von_mises` peaks). Proportion alignment (baseline, x-height, closed `d` bowl, open `e` eye, balanced `n` legs, elevated `s` peak and closed belly) was solved directly on the smooth gesture parameters while enforcing a minimum radius of curvature $R_{\min} \ge 4.2\text{ px}$ to prevent pinched turnarounds.

### Visual Iteration Log (Unweighted Centrelines)
- **Iter 1 → Iter 2:** Diagnosed and eliminated overly wide `d` bowls, floating `n` leg 1 feet, and stray horizontal entry segments on `C3` and `C4`.
- **Iter 2 → Iter 3:** Tightened `d` bowl closure (`~0.56 × xh`) right at the stem-crown junction, tucked `C3`/`C4` entry terminals cleanly onto the `d` bowl crown, dropped `C4`'s return oval cleanly beneath the baseline, and rebuilt `C2`'s Dennis breast-whorl strictly to the left/upper-left of `d`.
- **Iter 3 → Iter 4:** Locked `C2`'s 1-turn asymmetric breast-whorl unwinding smoothly into `d`'s bowl with zero collision against `e/n/s`, tightened `C4`'s lower `s` belly closure before releasing into the return oval, lifted `C1` and `C5`'s overhead canopy crests above `s`, and gave `C2`'s under-blade extra white-air clearance under `n_rebound`.

### Fixing `n_rebound` (Two Smooth $C^2$ Solutions)
Two distinct $C^2$ solutions to the `n` turnaround are explored across the family:
1. **Smooth CCW Hairline Retrace (`C1`, `C2`, `C3`, `C4`):** Leg 1 descends to the baseline and turns through a smooth, finite-curvature $C^\infty$ lobe ($R_{\min} = 5.1\text{–}6.5\text{ px}$, well above the hairline half-width $0.58\text{ px}$), so the rising hairline peels cleanly off leg 1's shaded right edge with zero pinch, zero bowtie, and zero curvature discontinuity.
2. **Single-Sign CW Jewel Micro-Loop (`C5`):** Leg 1 flows into a petite, airy clockwise foot-loop of the *same curvature sign* as the two arches ($R_{\min} = 7.7\text{ px}$, eliminating the negative curvature spike at `n_rebound` altogether!).

---

## 3. Stage 2 — Original-Ink-Calibrated Pressure Envelopes Respecting Letter Ductus

After locking the unweighted geometry, continuous pointed-nib pressure envelopes were calibrated from `offhand_ornamental_v2.style.json`:
- **Calligraphic slant alignment (not global `-178°`):** Instead of imposing the horizontal bird wing's `-178°` shade angle onto letters, each candidate sets `theta_shade_deg = (180° - slant) + 2.5°..4.0°` (`123.5°–136.0°`). Every letter downstroke (`d` cheek, `d` stem, `e` back, `n` legs 1 & 2) and the curved belly of `s` naturally shade together, while every rising upstroke (`-48°..-59°`) releases to pure hairline.
- **Original-ink asymmetry & contrast:** `asym_base = -0.04802`, `asym_kappa_slope = -0.00071`, and outward swell bias `asym_swell_bias = 0.20–0.24` keep inner letter counters (`d`, `e`) crisp and open. `kappa_release = 220–225` lifts nib pressure cleanly around tight turnarounds (`n_rebound`, `s_peak`).
- **Sweeps modulated via `regime_2` asymmetric envelopes:** Overhead canopies (`C1`, `C5`) and leftward under-blades (`C2`, `C4`) use `regime_2_open_pressure_envelope` medians (`u_peak = 0.477`, `sig_l = 0.323`, `sig_r = 0.239`, `env_power = 1.789`) projected into `env_coeffs`.
- **Stage 2 visual iteration:** On the first weighted pass, `C1`'s canopy (`7.2 px`) competed visually with `d`'s stem (risking a `t`-like reading), `C2`'s under-blade (`9.2 px`) outweighed the letters, `e` was too pale, and `0.92 px` hairlines faded slightly at 56 px web header height. Pass 2 tightened `shade_offset_deg` back onto the letter downstroke, boosted `e` and `s` belly shades, restrained canopy/under-blade blades below `d`'s primary stem weight, and raised hairlines to `1.13–1.17 px` (`6.3×–6.8×` contrast), yielding clean legibility from 6× magnification down to 56 px header scale.

---

## 4. Candidate Matrix & Verification Summary

| ID | Candidate | Topology & Systematic Parameter Variation | Slant | `n` Style | Width Range (Contrast) | `R_min` / `n_reb R` | Max $h\cdot\kappa$ | Export Max Err (Spine / L / R) | `edit_stroke` |
|---|---|---|---|---|---|---|---|---|---|
| **C1** | **Canopy Crown** | Overhead canopy arch spiraling continuously from above `s` into `d` bowl, pierced by slender ascender, buoyant right plume | `54°` | Smooth CCW retrace | `1.17–7.57 px` (`6.5×`) | `5.3 / 5.3 px` | `0.205` | `0.066 / 0.070 / 0.059 px` (`0.77°`) | Pass |
| **C2** | **Dennis Whorl & Under-Blade** | 1-turn asymmetric Dennis breast-whorl left/above `d` unwinding into `d` bowl + sweeping leftward under-blade | `51°` | Smooth CCW retrace | `1.15–7.66 px` (`6.7×`) | `6.0 / 6.0 px` | `0.175` | `0.066 / 0.063 / 0.061 px` (`0.56°`) | Pass |
| **C3** | **Editorial Scroll** | Upright editorial discipline, tucked `d` crown, broad teardrop `d` ascender scroll, taut `γ=3.85` contrast, soaring plume | `59°` | Smooth CCW retrace | `1.13–7.50 px` (`6.6×`) | `5.1 / 5.1 px` | `0.224` | `0.064 / 0.063 / 0.051 px` (`0.77°`) | Pass |
| **C4** | **Return Oval Frame** | Sweeping italic `dens` whose closed `s` unwinds into a continuous shaded under-sweep and airy open framing oval around `d` | `48°` | Smooth CCW retrace | `1.15–7.78 px` (`6.8×`) | `6.5 / 6.5 px` | `0.137` | `0.098 / 0.092 / 0.095 px` (`0.79°`) | Pass |
| **C5** | **Ribbon-Foot Canopy** | Lofty inner crest into `d` + single-sign CW jewel micro-loop `n` (zero curvature sign-flip!) + poised rightward sweep | `53°` | CW jewel micro-loop | `1.17–7.39 px` (`6.3×`) | `7.7 / 7.7 px` | `0.174` | `0.058 / 0.058 / 0.057 px` (`0.44°`) | Pass |

Every candidate has:
- `n_strokes = 1`, `closed = False`, `n_hobby_knots = 0`, `spine_kind = "bspline_kappa"`
- `max(h_inward * |kappa|) <= 0.224` (well below Deplume's `0.55` smooth-cap onset and `1.0` cusp threshold — zero bowties or pinches)
- Curvature-aware SVG export verified to `< 0.10 px` position error and `< 0.80°` tangent error on spine and both outline edges.

---

## 5. Files & Reproduction

- **Editable specs:** `specs/c1_canopy_crown.deplume.json` … `specs/c5_ribbon_canopy_loop.deplume.json`
- **Direct Deplume SVGs:** `outputs/c*.svg` (black on warm white `#141414 / #fdfdfc`), `outputs/c*_skate_orange.svg` (`#ff5a1f / #141414`), `outputs/c*_centreline.svg` (constant-width `1.55 px` unweighted centrelines)
- **Visual sheets:**
  - `outputs/family_large_scale.png` — large black-on-warm-white presentation sheet
  - `outputs/family_centrelines_and_kappa.png` — constant-width centrelines paired with $\kappa_{\text{norm}}(u)$ and $w(u)$
  - `outputs/family_magnification_audit.png` — 6× magnified outline audit of `d`, `d → e`, `n_rebound`, and `s`
  - `outputs/family_color_and_header.png` — skate-egg orange/black colorway and 56 px header-size check
- **Verification data:** `outputs/family_manifest.json`
- **Regenerate all specs, SVGs, and sheets:**
  ```bash
  DEPLUME_ROOT=/path/to/deplume python3 design/wordmark/intrinsic_v2/scripts/build_intrinsic_family.py
  ```
