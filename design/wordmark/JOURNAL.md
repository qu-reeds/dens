# dens Wordmark Design Journal — Single-Trajectory Deplume Study

**Date:** 2026-12-30  
**Status:** Exploratory design review (branch `design/dens-wordmark`; `master` and `docs/site/` untouched)  
**Engine pin:** `lmmx/deplume` (`research/contour-first`), commit `e6c7b2d1175871f46fc722e23036122ee1c69304`  
**Composition reference:** `dens_03_canopy_emblem` (used for overall balance only, not its 7-stroke / 5-join geometry)

## 1. Objective & Structural Constraint

Each candidate wordmark is **one continuous open pen trajectory** (`len(doc.strokes) == 1`, `closed == False`, `len(doc.rules) == 0`) in which the letters `d–e–n–s` and all canopy/cradle flourishes belong to the exact same `StrokeSpec` with joint Hobby $G^2$ spine, continuous $C^2$ variable width profile, integrated terminals, and transverse self-crossings. No independent letter outlines, butt joins, detached dots, pasted-on ornament, or font centreline tracing are used.

## 2. Historical Specimen Study (Deplume Recovery)

Using [`scripts/study_specimens.py`](scripts/study_specimens.py), Deplume's hybrid opposed-boundary + Steger subpixel-ridge recovery (`recover_hybrid_from_image`) and contour-first recovery (`recover_contour_first_from_image`) were run across six clean historical regions, together with `estimate_nib_width_model` and `estimate_separated_motif_prior`:

| Region | Source specimen | Method | Recovered strokes | Nib axis (corr $r$) | Macro-arc oval ($r_x / r_y$) | Terminals / cusps |
| --- | --- | --- | --- | --- | --- | --- |
| `vlp_engraving_top` | Jan van de Velde / Simon Frisius, *Vive la plume* (1605 engraving, Rijksmuseum `200649474`) | `hybrid` | 40 (36 substantial) | `-40°` (`r=0.54`) | `121.5 / 69.6` (`1.74:1`) | 45 taper, 27 round / 13 cusps |
| `vlp_engraving_bottom` | *Vive la plume* (1605 engraving, lower nested ovals) | `hybrid` | 42 (36 substantial) | `-50°` (`r=0.54`) | `126.0 / 71.2` (`1.77:1`) | 42 taper, 30 round / 4 cusps |
| `vlp_drawing_top` | Jan van de Velde, *Vive la plume* (1605 pen drawing, Rijksmuseum `200614227`) | `hybrid` | 57 (55 substantial) | `-35°` (`r=0.51`) | `126.3 / 66.9` (`1.89:1`) | 55 taper, 55 round / 9 cusps |
| `agg_top_ribbon` | Jan van de Velde, *Alle goede gifte* (1605 pen drawing, Rijksmuseum `200614254`) | `hybrid` | 69 (48 substantial) | `-40°` (`r=0.27`) | `97.9 / 58.0` (`1.69:1`) | 49 taper, 47 round / 10 cusps |
| `agg_bottom_weaves` | *Alle goede gifte* (1605 pen drawing, lower weaves) | `hybrid` | 58 (47 substantial) | `-60°` (`r=0.36`) | `100.5 / 66.3` (`1.52:1`) | 56 taper, 38 round / 16 cusps |
| `historic_et_italic` | Historic italic `et` ligature (`et_original_crop.png`) | `contour_first` | 4 (3 substantial) | `-25°` (`r=0.27`) | `163.4 / 91.9` (`1.78:1`) | 6 round / 0 cusps |

### Representative Clean Trajectories Transported

Full per-stroke measurements are archived in [`analysis/recovered_parameters.json`](analysis/recovered_parameters.json) and visualized in [`analysis/specimen_strokes_summary.png`](analysis/specimen_strokes_summary.png). The specific clean trajectories supplying our re-stroking priors:

| Source stroke ID | Role | Length | Signed turn | Norm $|\kappa|L$ (med / p90) | Aspect | Contrast (p90/p10 / peak) | Opposed asym p90 ($\text{corr}(\text{asym},\kappa)$) | Terminals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `vlp_engraving_top:s007` | S-wave sweep | 436 px | `+71.8°` | `1.91 / 2.76` | `2.85:1` | `4.20× / 4.49×` | `0.173 (+0.34)` | `taper → taper` |
| `vlp_engraving_top:s009` | Broad open oval | 809 px | `-336.9°` | `8.81 / 10.36` | `1.80:1` | `3.11× / 3.48×` | `0.121 (+0.18)` | `taper → round` |
| `vlp_engraving_bottom:s009` | Lower S-sweep | 481 px | `-51.0°` | `2.78 / 16.02` | `2.11:1` | `4.50× / 5.02×` | `0.184 (+0.17)` | `taper → taper` |
| `vlp_engraving_bottom:s007` | Broad arch | 900 px | `-173.1°` | `6.63 / 13.78` | `2.78:1` | `2.98× / 3.70×` | `0.206 (+0.59)` | `round → round` |
| `vlp_drawing_top:s022` | Upper canopy arch | 317 px | `-73.6°` | `1.27 / 2.56` | `4.43:1` | `4.21× / 4.42×` | `0.246 (+0.00)` | `round → taper` |
| `agg_top_ribbon:s042` | Broad upper arch | 355 px | `+164.3°` | `2.97 / 3.49` | `1.85:1` | `3.71× / 3.89×` | `0.117 (+0.02)` | `round → taper` |
| `agg_top_ribbon:s047` | Bold diagonal swell | 226 px | `+109.5°` | `5.16 / 15.22` | `1.04:1` | `6.61× / 8.47×` | `0.118 (-0.15)` | `taper → round` |
| `agg_bottom_weaves:s051` | Sweeping cradle | 606 px | `-206.9°` | `4.96 / 27.13` | `3.86:1` | `4.71× / 5.26×` | `0.157 (-0.03)` | `taper → taper` |
| `agg_bottom_weaves:s031` | Low-$\kappa$ S-wave | 325 px | `+12.2°` | `2.51 / 3.72` | `5.57:1` | `2.88× / 2.95×` | `0.095 (+0.04)` | `round → round` |
| `historic_et_italic:s002` | S-wave canopy | 528 px | `-33.2°` | `8.71 / 15.17` | `2.34:1` | `3.08× / 3.65×` | `0.009 (-0.38)` | `round → round` |
| `historic_et_italic:s001` | Sweeping bowl | 998 px | `+317.5°` | `5.29 / 9.75` | `1.49:1` | `3.35× / 3.42×` | `0.009 (+0.23)` | `round → round` |

Across the 25 selected clean 1605 Dutch trajectories, median loop/sweep aspect is `1.85:1`, normalized curvature median/p90 is `5.89 / 13.35`, contrast is `3.11×–6.61×`, and opposed-boundary asymmetry p90 is `0.139` with positive curvature coupling on broad sweeps (`+0.18` to `+0.59`).

## 3. Reusable Re-Stroking Procedure

[`scripts/restroke.py`](scripts/restroke.py) transports these recovered parameters onto any editable open `DuctusSpec` directly through Deplume's own engine:

1. Solves the open chain through `deplume.geometry.solve_hobby_spline(knots, closed=False)` with zero interior corners (`point_type="smooth"` throughout).
2. Interpolates knot pressure, semantic modulation, and asymmetry via monotone PCHIP along arc length (avoiding cubic ringing) and evaluates `deplume.geometry.eval_pen_half_widths` using the transported `PenSpec`.
3. Applies curvature-coupled opposed-boundary asymmetry (`asym_base + asym_kappa_gain * tanh(35κ)`) and an inner-offset curvature guard (`|κ|·h <= 0.56`, strictly below Deplume's `0.88` hard cusp clamp) before emitting a compact editable `width_profile` (`list[WidthSample]`) and integrated terminals (`taper` or spine-aligned $G^1$ `teardrop`).
4. Expands the single `StrokeSpec` via `deplume.stroke.expand_stroke` and serializes the exact cubic outline with `fill-rule="nonzero"` so self-crossings remain solid ink (see [`DEPLUME_PROPOSAL.md`](DEPLUME_PROPOSAL.md)).

## 4. Three Distinct Candidates & Aesthetic Iterations

Three genuinely different single-trajectory stroke orders, crossings, and nib characters were developed and refined across three full visual and high-magnification iterations:

1. **I. Canopy Arch ([`specs/dens_01_canopy_arch.deplume.json`](specs/dens_01_canopy_arch.deplume.json))** — *Reverse-entry full-width canopy*: enters from an integrated $G^1$ teardrop finial above `s`, sweeps right-to-left across a broad italic S-wave canopy (`-28°` broad nib, quoting `et:s002` and `vlp_drawing_top:s022`), descends into an uncial-italic `d`, closes `d`'s bowl cleanly along the stem, and flows forward through `e → n → s`. Closest in compact horizontal poise to the third canopy reference, while remaining one continuous open stroke.
2. **II. Van de Velde Sweep ([`specs/dens_02_velde_flourish.deplume.json`](specs/dens_02_velde_flourish.deplume.json))** — *Forward pointed-flex ductus with overhead return canopy*: starts at `d`'s bowl, rises into a tall slanted *Vive la plume* ascender loop (`-44°` pointed flex nib, quoting `vlp_engraving_top:s007/s009` and `agg:s047`), sweeps foot-to-bar into `e → n → s`, and launches from `s`'s base through an airy, wide counter-clockwise overhead framing sweep bisecting `d`'s ascender loop cleanly in mid-air.
3. **III. Crest & Cradle ([`specs/dens_03_ribbon_cradle.deplume.json`](specs/dens_03_ribbon_cradle.deplume.json))** — *Diagonal counterbalanced brow and baseline cradle*: enters from a poised low-curvature *Alle goede gifte* horizontal brow over `d` (`-36°` firm hybrid quill, quoting `agg_bottom_weaves:s051/s031` and `agg_top_ribbon:s042`), descends through `d → e → n → s`, and unfurls leftward into a restrained sweeping baseline cradle beneath `s–n–e`. Lower contrast (`3.94×`) and sturdy hairlines prioritize small navbar legibility and diagonal equilibrium.

### Key Iteration Fixes (Iter 1 → Iter 2 → Iter 3)

- **Iteration 1 → 2:**
  - *`s` figure-8 elimination:* In Iteration 1, sending the `n → s` entry hairline across `s`'s waist to its upper-right closed the upper counter into a figure-8. Replaced on Candidates I & III with an open-upper-bay italic `s` (hairline entering upper-left and turning tightly through the top cap) and on Candidate II with an open cursive launch.
  - *Unslashed `d` bowl:* Candidate I's Iteration 1 mid-stem crossing read slightly like a barred `đ` at 28 px; re-routed the bowl return smoothly onto `d`'s stem to exit cleanly from `d`'s foot into `e`'s rising bar.
  - *Grounded `n` foot:* Tightened the hairline rebound at the foot of `n`'s first stem from a wide U-cup into a stem-hugging $G^2$-smooth return.
  - *Candidate III `d` legibility:* Replaced the Iteration 1 `d-e` crest balloon (which obscured `d`'s upper bowl closure) with the upper-left *Alle goede gifte* crest brow + closed `d` bowl + sweeping baseline cradle.
- **Iteration 2 → 3:**
  - *Numerical guard violation fixed on Candidate III:* Iteration 2 flagged `max |κ|·h = 0.836` (> `0.80` limit) inside Candidate III's `s` cap turn. Relaxed the cap and rebound radii and tightened `inner_radius_guard=0.56` with denser `width_profile` sampling (`176–180` samples), bringing all three candidates to `max |κ|·h <= 0.59` (`0` clamped samples).
  - *Candidate II `s` clarity:* Iteration 2's teardrop cursive `s` read slightly oval at 22 px; gave Candidate II a crisp S-inflected head and wider unpinched lower oval launch into the return canopy.
  - *Stem unification & negative space:* Aligned the returning pass of `d`'s bowl directly along `d`'s shaded stem centerline (eliminating narrow vertical white slivers visible at 6× magnification), flattened Candidate III's upper brow from a `?`-hook into a poised horizontal arch, extended its baseline cradle slightly further left, and refined Candidate I's teardrop finial collar.

## 5. Numerical Verification & Magnified Outline Audit

All measurements are exported to [`outputs/verification.json`](outputs/verification.json) and visually inspected at high magnification in [`outputs/magnification_audit.png`](outputs/magnification_audit.png):

| Candidate | Open 1-stroke | Knots / corners | Length | Max smooth $\Delta P$ / $\Delta\theta$ | Median $\Delta\kappa$ | Max $\|\kappa\|\cdot h$ (clamped) | Boundary kinks | Self-crossings | Width range (p90/p10 contrast) | Ink coverage (aspect) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **I. Canopy Arch** | `True` | `45 / 0` | `2587 px` | `0.00000 px / 0.0000°` | `0.00221` | `0.590 (0)` | `0` | `5` | `1.2–20.1 px (5.41×)` | `7.4% (2.13:1)` |
| **II. Van de Velde Sweep** | `True` | `49 / 0` | `3251 px` | `0.00000 px / 0.0000°` | `0.00235` | `0.550 (0)` | `0` | `7` | `0.9–19.8 px (4.78×)` | `8.3% (1.88:1)` |
| **III. Crest & Cradle** | `True` | `46 / 0` | `2722 px` | `0.00000 px / 0.0000°` | `0.00261` | `0.589 (0)` | `0` | `2` | `0.9–18.2 px (3.94×)` | `7.3% (1.78:1)` |

Key transition checks (all exact $G^2$ smooth joins):
- **I. Canopy Arch:** `canopy_to_d` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00006$), `d_to_e` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00482$), `canopy_crest` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00015$).
- **II. Van de Velde Sweep:** `d_to_e` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00337$), `e_to_n` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00101$), `s_to_canopy` ($\Delta\theta=0.000^\circ$), `canopy_crest` ($\Delta\theta=0.000^\circ$).
- **III. Crest & Cradle:** `canopy_to_d` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00055$), `d_to_e` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00381$), `e_to_n` ($\Delta\theta=0.000^\circ$, $\Delta\kappa=0.00071$).

## 6. Deliverables on This Branch

- **Clean presentation sheet:** [`outputs/design_sheet.png`](outputs/design_sheet.png) — warm white (`#fdfdfc`), skate-egg orange/black (`#ff671f` / `#141414`), and realistic `dens` header sizes (28 px desktop navbar, 22 px mobile drawer, 62 px orange hero).
- **Separate diagnostic sheet:** [`outputs/diagnostic_sheet.png`](outputs/diagnostic_sheet.png) — arc-length trajectory direction, variable width & asymmetry curves, crossing locations, numerical checks, and recovered historical parameters.
- **High-magnification outline audit:** [`outputs/magnification_audit.png`](outputs/magnification_audit.png) — close-up inspection of `d → e`, canopy/crest transitions, `n` rebound, and `s` cap/exit.
- **Editable Deplume specs & generated SVGs:** [`specs/`](specs/) (`.deplume.json`) and [`outputs/`](outputs/) (`*_warm.svg`, `*_orange.svg`, `*_mark.svg`).
- **Separate Deplume enhancement proposal:** [`DEPLUME_PROPOSAL.md`](DEPLUME_PROPOSAL.md).
