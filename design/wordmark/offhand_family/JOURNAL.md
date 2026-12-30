# Off-Hand Ornamental Single-Trajectory `dens` Family — Design Journal

**Date:** 2026-12-30  
**Status:** Exploratory design review (branch `design/dens-wordmark`; `master` and `docs/site/` untouched; earlier hand-plotted exploration preserved intact in `../`)  
**Engine pin:** `lmmx/deplume` (`research/reference-corpus`), commit `018245ad`  
**Style profile:** `corpus/profiles/offhand_ornamental_v1.style.json` (`schema_version = deplume.style_profile.v1`, fitted on 12 QC-accepted motifs / 463 strokes / 14,357 samples across W. E. Dennis's 1896 swan flourish, bird plume fan, American eagle, and lattice swan)

## 1. Shift in Method

The earlier three-candidate pass (`design/wordmark/specs/`) hand-plotted italic cursive letters and attached canopies or cradles around them. That line of exploration is kept intact as a checkpoint, and this new family replaces the construction method from first principles:

- Every letterform (`d`, `e`, `n`, `s`) is composed parametrically in [`scripts/compose_offhand.py`](scripts/compose_offhand.py) from `offhand_ornamental_v1`-governed primitives:
  - **Tilted elliptical loops & arches** (`_elliptical_arc`) parameterized by `profile.loop_train.aspect_ratio` (`q10=1.70`, `median=2.07`, `q90=2.93`) and `profile.nested_whorl.scale_step` (`0.655`).
  - **Low-curvature off-hand sweeps** (`_sweep_arc`) governed by `profile.feather_fan.arch_over_length` (`0.09–0.14`) and `profile.kinematics`.
  - **Seamless $G^2$ Hobby welding** into **ONE continuous open `StrokeSpec`** (`closed=False`, `0` interior corners) per wordmark.
- Continuous $C^2$ variable width and left/right asymmetric expansion follow `profile.nib_dynamics` directly: directional nib exponent $\gamma = 2.2$, blended two-factor width law, direction-invariant curvature-asymmetry coupling (`slope = +0.00718`, `intercept = +0.007`), and tapered entry/exit terminals (`start_taper_fraction`, `end_taper_fraction`), with a smooth inner-offset curvature guard (`|κ|·h <= 0.54`, well below Deplume's `0.88` hard clamp).

## 2. Systematic Parameter Exploration (6-Member Family)

[`scripts/generate_family.py`](scripts/generate_family.py) varies three compositional topologies alongside the profile's meaningful construction parameters — forward slant (`26°–38°`), elliptical loop aspect (`1.82–2.30`), bimodal off-hand nib axis (`-74°` horizontal-blade mode near the `-82°` profile median vs `-52°..-48°` oblique-blade mode near `q90 = -32.2°`), target contrast (`4.8×–6.0×`), and sweep scale (`0.96–1.08`):

| Variant | Topology / stroke order | Slant | Loop aspect | Nib axis (mode) | Contrast target | Sweep scale |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| **A1** (`dens_oh_a1_whorl_under_blade`) | Forward tilted-oval `d` + soaring ascender oval → `e–n–s` → horizontal off-hand under-blade | `32°` | `2.05` | `-74°` (horizontal blade) | `5.2×` | `1.00` |
| **A2** (`dens_oh_a2_whorl_dennis_whip`) | Forward oblique `d` whorl → `e–n–s` → ascending diagonal Dennis plume whip | `38°` | `2.30` | `-52°` (oblique blade) | `5.8×` | `1.04` |
| **B1** (`dens_oh_b1_canopy_horiz_blade`) | Reverse-entry overhead S-arch sweep → tilted `d–e–n–s` → open tapered bay exit | `26°` | `1.82` | `-74°` (horizontal blade) | `4.8×` | `0.96` |
| **B2** (`dens_oh_b2_canopy_oblique_sweep`) | Reverse-entry overhead S-arch sweep → oblique elongated `d–e–n–s` → open exit | `36°` | `2.25` | `-50°` (oblique blade) | `5.6×` | `1.08` |
| **C1** (`dens_oh_c1_framing_oval_horiz`) | Forward tilted `d–e–n–s` → grand overhead framing oval bisecting `d`'s ascender | `30°` | `2.05` | `-74°` (horizontal blade) | `5.0×` | `1.00` |
| **C2** (`dens_oh_c2_framing_oval_dramatic`) | High-slant forward `d–e–n–s` → wide oblique framing oval return | `38°` | `2.30` | `-48°` (oblique blade) | `6.0×` | `1.08` |

## 3. Visual Inspection & Iterative Refinements (Iter 1 → Iter 4)

Every iteration was rendered at large scale (`family_large_scale.png`) and audited via trajectory/width diagnostics (`family_diagnostics.png`):

- **Iteration 1 → 2:** Fixed two major compositional bugs revealed immediately on visual inspection: (a) reversed phase entry on `d_ascender_oval` caused an inward waist hook on Topologies A & C (`phi_start = +48°` lay past `d_bowl`'s exit), and (b) misaligned `n` Arch 2 start angle (`-155°`) wrapped backward across leg 1 into a pretzel loop. Relaxed `s_cap` turn radii so `max |κ|·h` dropped from `0.88` to `0.43–0.55` (`0` clamped samples across all 6 variants).
- **Iteration 2 → 3:** Eliminated the remaining waist kink on forward `d` by terminating `d_bowl` at `phi = -288°` (rising tangent) directly into `d_ascender_oval` (`+108° → -138°`); shifted `n` Arch 2 strictly right of leg 1 (`phi = -46° → +44°`) so leg 1 and Arch 2 form two clean, uncrossed slanted elliptical arches; widened `s`'s horizontal S-throw; and increased arc-length width smoothing ($\sigma = 3.6$) for silky steel-nib transitions.
- **Iteration 3 → 4:** Closed `d`'s upper-right bowl shoulder cleanly against `d`'s ascender (`phi_start = +16°`, eliminating `cl` ambiguity on A1/A2/C1/C2); raised `e`'s diagonal entry (`phi_start = +34°`) to bisect `e`'s eye cleanly; tightened `n`'s stem-hugging rebound; gave A2 the unmistakable S-inflected `s` launching the ascending Dennis whip; and trimmed `B1`/`B2`'s `s` exit cleanly inside `s`'s lower-left bay without re-crossing `n → s`.

## 4. Continuity, Outline & Profile-Conformance Verification

Full metrics live in [`outputs/audit.json`](outputs/audit.json), [`outputs/family_diagnostics.png`](outputs/family_diagnostics.png), and [`outputs/family_magnification_audit.png`](outputs/family_magnification_audit.png):

| Variant | Knots (0 corners) | Length | Max $\Delta P$ / $\Delta\theta$ | Max $\|\kappa\|\cdot h$ (clamped) | Boundary kinks | Width range (p90/p10) | `offhand_ornamental_v1` primitives / whole |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A1** | `53` | `2927 px` | `0.00000 px / 0.0000°` | `0.557 (0)` | `0` | `1.1–15.2 px (4.60×)` | **`1.000 (PASS)`** / `0.754` |
| **A2** | `54` | `2863 px` | `0.00000 px / 0.0000°` | `0.548 (0)` | `0` | `1.0–14.2 px (4.78×)` | **`1.000 (PASS)`** / `0.750` |
| **B1** | `50` | `2689 px` | `0.00000 px / 0.0000°` | `0.494 (0)` | `0` | `1.1–15.1 px (4.59×)` | **`1.000 (PASS)`** / `0.752` |
| **B2** | `50` | `2898 px` | `0.00000 px / 0.0000°` | `0.498 (0)` | `0` | `1.1–15.7 px (5.12×)` | **`1.000 (PASS)`** / `0.754` |
| **C1** | `59` | `3575 px` | `0.00000 px / 0.0000°` | `0.543 (0)` | `0` | `1.1–15.0 px (4.79×)` | **`1.000 (PASS)`** / `0.757` |
| **C2** | `59` | `3819 px` | `0.00000 px / 0.0000°` | `0.497 (0)` | `0` | `1.0–16.6 px (5.35×)` | **`1.000 (PASS)`** / `0.759` |

*Note on whole-stroke vs. constituent-primitive profile scores:* `offhand_ornamental_v1.style.json`'s kinematic Mahalanobis envelope was fitted on individual `~100–600 px` corpus strokes, where normalized curvature $\tilde{\kappa} = L \cdot \kappa$ scales with stroke length $L$. When a single continuous wordmark spans `2,700–3,800 px` across four letters, its constituent loops, sweeps, and bridges score **`1.000 (PASS)`** on all 5 profile checks (`kinematic_envelope_inlier_rate`, `log_mvc_energy`, `nib_directional_width_coupling_r`, `width_contrast_ratio`, `terminal_tip_ratio`), while the whole-word stroke passes width contrast, nib coupling, MVC smoothness, and taper (`score = 0.750–0.759`) with only whole-word $L\cdot\kappa$ exceeding single-motif length scaling.

## 5. Files & Reproduction

- **Large-scale presentation sheet (black on warm white):** [`outputs/family_large_scale.png`](outputs/family_large_scale.png)
- **Diagnostic sheet (trajectory direction, width, continuity, profile checks):** [`outputs/family_diagnostics.png`](outputs/family_diagnostics.png)
- **High-magnification outline audit:** [`outputs/family_magnification_audit.png`](outputs/family_magnification_audit.png)
- **Editable Deplume specs & SVGs:** [`specs/`](specs/) (`*.deplume.json`) and [`outputs/`](outputs/) (`*_warm.svg`, `*_mark.svg`, `audit.json`)

```bash
python design/wordmark/offhand_family/scripts/generate_family.py \
  --profile /path/to/deplume/corpus/profiles/offhand_ornamental_v1.style.json
```
