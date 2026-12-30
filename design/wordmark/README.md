# dens Wordmark Design Exploration (Deplume Single-Trajectory)

Design branch workspace for three visually distinct single-trajectory `dens` wordmark candidates built directly on `lmmx/deplume` (`research/contour-first`, pinned at `e6c7b2d1175871f46fc722e23036122ee1c69304`). The live site (`docs/site/`) and `master` are untouched pending selection.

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
