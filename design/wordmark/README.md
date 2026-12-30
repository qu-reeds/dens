# dens Wordmark Design Exploration (Deplume Single-Trajectory)

Design branch workspace for single-trajectory `dens` wordmark explorations. The live site (`docs/site/`) and `master` remain untouched pending selection.

## Current Line: First-Class Intrinsic-Curvature Family (`intrinsic_v2/`, Deplume `1bf92251`)

Five single-continuous-trajectory `dens` wordmarks constructed directly in signed curvature space $\kappa_{\text{norm}}(u)$ as first-class cubic B-spline `IntrinsicSpineSpec(kind="bspline_kappa")` strokes (`knots=[]`, zero Hobby refits) with original-ink-calibrated `ContinuousWidthSpec` envelopes from `corpus/profiles/offhand_ornamental_v2.style.json`, exported directly via Deplume's curvature-aware cubic exporter:

- **[`intrinsic_v2/outputs/family_large_scale.png`](intrinsic_v2/outputs/family_large_scale.png)** — Large-scale black-on-warm-white comparison sheet (`#141414` on `#fdfdfc`).
- **[`intrinsic_v2/outputs/family_centrelines_and_kappa.png`](intrinsic_v2/outputs/family_centrelines_and_kappa.png)** — Unweighted constant-width centrelines paired with continuous $C^2$ $\kappa_{\text{norm}}(u)$ and $w(u)$ profiles (showing the resolved $C^2$ `n_rebound` transition).
- **[`intrinsic_v2/outputs/family_magnification_audit.png`](intrinsic_v2/outputs/family_magnification_audit.png)** — 6× magnified curvature-aware outline audit across `d`, `d → e`, `n_rebound`, and `s`.
- **[`intrinsic_v2/outputs/family_color_and_header.png`](intrinsic_v2/outputs/family_color_and_header.png)** — Skate-egg orange/black colorway (`#ff5a1f` on `#141414`) and 56 px header-size legibility check.
- **[`intrinsic_v2/JOURNAL.md`](intrinsic_v2/JOURNAL.md)** — Intrinsic-curvature method, unweighted/weighted iteration notes, parameter matrix, and `verify_stroke_export_bounds` verification summary.
- **[`intrinsic_v2/specs/`](intrinsic_v2/specs/)** & **[`intrinsic_v2/outputs/`](intrinsic_v2/outputs/)** — Editable `.deplume.json` specs, standalone SVGs, and `family_manifest.json`.

---

## Earlier Checkpoint (Preserved): Off-Hand Ornamental Compositional Family (`offhand_family/`, Deplume `018245ad`)

Six single-continuous-trajectory `dens` wordmarks composed from `corpus/profiles/offhand_ornamental_v1.style.json` primitives via Hobby splines (preserved intact for comparison):

- **[`offhand_family/outputs/family_large_scale.png`](offhand_family/outputs/family_large_scale.png)** — Large-scale comparison sheet (black ink `#141414` on warm white `#fdfdfc`).
- **[`offhand_family/outputs/family_diagnostics.png`](offhand_family/outputs/family_diagnostics.png)** — Single-trajectory direction, $C^2$ width/asymmetry, continuity checks, and `offhand_ornamental_v1` profile conformance.
- **[`offhand_family/outputs/family_magnification_audit.png`](offhand_family/outputs/family_magnification_audit.png)** — High-magnification outline audit across `d`, `d → e`, `n`, and `s`.
- **[`offhand_family/JOURNAL.md`](offhand_family/JOURNAL.md)** — Compositional grammar, parameter matrix, iteration notes, and verification summary.
- **[`offhand_family/specs/`](offhand_family/specs/)** & **[`offhand_family/outputs/`](offhand_family/outputs/)** — Editable `.deplume.json` specs, standalone SVGs, and `audit.json`.

---

## Earlier Checkpoint (Preserved): Hand-Plotted Italic/Flourish Pass (Deplume `e6c7b2d`)

Preserved intact for comparison (`specs/`, `outputs/`, `JOURNAL.md`).

## Key Files

- **[`outputs/design_sheet.png`](outputs/design_sheet.png)** — Clean presentation sheet: black ink on warm white (`#fdfdfc`), skate-egg orange/black (`#ff671f` / `#141414`), and realistic `dens` header mockups (28 px desktop navbar, 22 px mobile drawer, 62 px hero).
- **[`outputs/diagnostic_sheet.png`](outputs/diagnostic_sheet.png)** — Separate diagnostic sheet showing the single open trajectory with direction, variable width/asymmetry curves, crossings, continuity metrics, and recovered historical parameters.
- **[`outputs/magnification_audit.png`](outputs/magnification_audit.png)** — High-magnification expanded outline audit across `d → e`, canopy/crest transitions, `n` rebound, and `s` cap/exit.
- **[`JOURNAL.md`](JOURNAL.md)** — Concise design journal (recovered historical stroke table, re-stroking method, iterations, and verification).
- **[`DEPLUME_PROPOSAL.md`](DEPLUME_PROPOSAL.md)** — Separate proposal for general-purpose additions to Deplume (`fill-rule="nonzero"` for self-crossing open strokes and single-stroke outline audit helper).
- **[`specs/`](specs/)** — Editable `deplume.v1` `.deplume.json` documents (1 open `StrokeSpec` each).
- **[`outputs/`](outputs/)** — Generated standalone SVGs (`*_warm.svg`, `*_orange.svg`, `*_mark.svg`) and `verification.json`.
- **[`analysis/`](analysis/)** — Deplume-recovered historical parameters (`recovered_parameters.json`) and visual stroke selection summary (`specimen_strokes_summary.png`).

## Reproduction

With `lmmx/deplume` checked out at `e6c7b2d1175871f46fc722e23036122ee1c69304` and installed (`pip install -e ".[dev]"`):

```bash
# 1. Recover historical stroke parameters from Vive la plume, Alle goede gifte, and historic et
python design/wordmark/scripts/study_specimens.py --deplume-root /path/to/deplume --et-crop /path/to/et_original_crop.png

# 2. Build editable .deplume.json specs, SVGs, verification report, and presentation/diagnostic sheets
python design/wordmark/scripts/build_candidates.py
```
