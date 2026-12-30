# Research Baseline

Exploratory empirical benchmark and standalone parametric stroke prototype handed over as input material for `deplume`. This directory is **not** `deplume`'s library API or architecture; it preserves the reusable geometry code, tests, benchmark tables, and portable experiment scripts from the preceding vector-reconstruction investigation.

Third-party reference rasters, contact sheets containing them, and traced outline derivatives of those rasters are intentionally omitted from this repository. All scripts accept user-supplied inputs via CLI flags.

## Directory Layout

- [`prototype/`](prototype/) — Standalone Python package (`dens_ligature`) implementing Hobby (1986) G2 cubic spines, an elliptical broad-nib `CalligraphicPen`, C2 natural cubic-spline asymmetric `(wl, wr)` offsets, integrated G1 tangent-blended teardrop/ball terminals, shared joins, `skia-pathops` union, evaluation/curvature metrics, unit tests, and three original procedural example specs.
- [`benchmark/results/`](benchmark/results/) — Scrubbed numeric benchmark tables (`comparison_table.csv`, `comparison_results.json`) and recorded tool/commit versions (`environment_versions.json`) from evaluating five tool families on a 740×576 italic `et` ligature reference.
- [`benchmark/scripts/`](benchmark/scripts/) — Portable CLI scripts to reproduce the full extraction, tracing, temporary OTF/TTF compilation, stroke-reconstruction, parametric-fitting, and alignment-strict scoring pipeline on any user-supplied raster glyph.

## Empirical Benchmark Findings

All candidates were evaluated at identical resolution and alignment (zero warping/re-registration) using binary `IoU@0.5`, continuous-alpha `Soft IoU`, normalized XOR, and symmetric marching-squares boundary distances (`BD mean` / `BD p95`). Reference antialiasing uncertainty alone (`α=0.3` vs `α=0.7`) measured `IoU = 0.9234`, `BD mean = 1.21 px`, `BD p95 = 1.35 px`.

| Family / Candidate | IoU@0.5 | Soft IoU | XOR/Ref | BD mean (px) | BD p95 (px) | Geometry / Parameters | Notes |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `potrace` 1.16 (default `-O 0.2`) | 0.9883 | 0.9414 | 0.0117 | 0.215 | 0.431 | 2c / 96 seg / 284 pt | High pixel accuracy, arbitrary handles (~10% H/V), curvature shocks (`\|Δκ\| p90 = 0.1559 1/px`) |
| `potrace` 1.16 (smooth `-O 0.5`) | 0.9873 | 0.9409 | 0.0128 | 0.235 | 0.487 | 2c / 67 seg / 201 pt | Fewer curves, still non-typographic node placement |
| `vtracer` 1.1.0 (bw smooth) | 0.9749 | 0.9362 | 0.0256 | 0.410 | 0.818 | 2c / 166 seg / 498 pt | Dominated by Potrace and `img2bez`; ~31% non-G1 joins and short micro-segments |
| `img2bez` 0.1.0 (`clean`, `acc=0.5`, `grid=0`) | **0.9866** | **0.9406** | **0.0135** | **0.249** | **0.544** | **2c / 42 seg / 110 pt** | **Best outline reconstruction**: 77.9% H/V extrema handles, `min_seg = 10.34 px`, `\|Δκ\| p90 = 0.0117 1/px` (13× smoother than Potrace) |
| `img2bez` 0.1.0 (`clean`, `smooth-g2`) | 0.9714 | 0.9329 | 0.0291 | 0.451 | 1.382 | 2c / 47 seg / 141 pt | All-smooth G2 harmonization rounds sharp joins |
| `centerline` 0.0.1 (`x,y,r` envelope, `err=2.0`) | 0.9727 | 0.9321 | 0.0274 | 0.429 | 0.862 | 3 strokes / 85 spans (312 params) | Exact Voronoi medial-axis `(x(t), y(t), r(t))` disc envelope; accurate but dense and circular-disc only |
| `centerline` 0.0.1 (const-width preview) | 0.6295 | 0.6239 | 0.4301 | 5.957 | 12.230 | 3 strokes / 174 spans | Default constant-width SVG preview is **not** a variable-width reconstruction |
| `penstroke` 0.2.0 (Eulerian ribbon) | 0.8438 | 0.8217 | 0.1584 | 2.286 | 12.217 | 3 strokes / 720 samples (1440 seg) | Raster thinning clips ball terminals and dense polygonal output is unsuitable for editing |
| `kurbo-curve-fit-stroke` (3 strokes) | 0.9254 | 0.9018 | 0.0765 | 1.074 | 2.767 | 3 strokes / 27 knots (81 params) | Clean Hobby/Levien G2 spines and interpolatable stroking, but symmetric-only widths cannot express broad-nib stress or optical left/right asymmetry |
| `whateverfont` 0.1.1 (`Pen` + asym `wl/wr` + 4 balls) | 0.9407 | 0.9136 | 0.0605 | 0.853 | 2.379 | 3 strokes / 24 knots / 4 balls (123 params) | Elliptical pen + asymmetric `wl`/`wr` captures broad-nib contrast; separate unioned ellipses leave slight neck notches |
| `dens_ligature` prototype (vs 42-curve `img2bez` ref) | 0.9526 | 0.9531 | 0.0483 | 0.693 | 2.079 | 3 strokes / 4 integrated teardrops | Hobby G2 spines + elliptical pen + C2 natural cubic widths + integrated G1 teardrop caps eliminate terminal union notches (`\|Δκ\| med = 0.00032`, `p90 = 0.0318`) |

### Failed or Impractical Tools (Recorded)

- **OpenToonz `CenterlineVectorizer`**: No Ubuntu apt package or official Linux binary; ToonzScript runs inside the Qt GUI Script Console rather than a headless CLI and exports `.pli` (upstream SVG export has open coordinate/framing bug `opentoonz#6848`).
- **`MFEK/stroke` (`047ef6d`)**: Pinned Rust dependencies fail to compile on modern toolchains (`time v0.3.29` hits Rust 1.80+ `E0282`, and `skia-bindings v0.66.3` fails during source Skia `git-sync-deps`).
- **`img2bez --profile photo`**: Pre-blur dissolves thin hairlines into 6 disconnected blobs (`IoU@0.5 = 0.8020`, `BD p95 = 15.07 px`); kept in the table as a contrast against `--profile clean`.

## Geometric Lessons from the Prototype

1. **Exact Hobby (1986) G2 solver details**:
   - Hobby's velocity function already embeds the `1/3` factor; dividing by `3` again collapses semicircle accuracy from `0.000 px` to `>4 px`.
   - Mock curvatures satisfy $\kappa(0) \propto (\phi - 2\theta)$ and $\kappa(1) \propto (\theta - 2\phi)$, giving a strictly diagonally dominant positive-definite tridiagonal system $[b_i,\, 2(b_i + a_i),\, a_i]$ with RHS $-2 b_i \psi_i - a_i \psi_{i+1}$. The opposite sign induces alternating curvature oscillations across S-wave inflections (fixing this cut outline `|Δκ| p90` by 18×).
2. **Smooth width profiles vs monotone clamping**:
   - `PchipInterpolator` flattens derivatives to zero at every local width extremum, creating periodic "sausage" pinches along modulated strokes. Replacing it with `CubicSpline(..., bc_type="natural")` and fitting each smooth side run globally with continuous `np.gradient` tangents eliminates wavy pinches.
3. **Integrated G1 tangent-blended terminals**:
   - Boolean-unioning separate ellipses onto stroke ends introduces concave pinch notches at the neck. Splicing G1 tangent-matched neck-to-bulb cubic transitions directly into the stroke's closed contour produces clean calligraphic ball/teardrop terminals without boolean creases.
4. **Best outline vs best design representation diverge**:
   - `img2bez` produces the cleanest static outline (42 extrema-placed cubics), whereas a compact calligraphic spine + elliptical pen + asymmetric width + integrated terminal model is far more editable for designing new letterforms and ligatures.

## Limitations and Open Problems for `deplume`

These are the concrete limitations of the `prototype/` code that a dedicated graphics library should solve cleanly:

1. **Dense numerical offset fitting instead of analytical/extrema-disciplined outlines**: `dens_ligature.stroke` expands strokes by densely sampling `(spine, wl, wr)` and recursively fitting cubics, yielding ~90–160 segments per glyph rather than extrema-placed font-grade contours (~40 segments) with stable point counts across parameter changes.
2. **Non-differentiable boolean unions**: `skia-pathops` union changes contour topology and segment count discontinuously across edits, blocking both variable-font outline interpolation and smooth gradient-based inverse fitting.
3. **Derivative-free inverse fitting**: `fit_parametric_to_svg.py` relies on slow block-Powell optimization over rasterized XOR + SDF loss rather than analytical contour-distance or differentiable vector/raster optimization.
4. **Heuristic teardrop contact angles and inner-offset self-intersections**: Unspecified `phi_l_deg`/`phi_r_deg` angles fall back to a fixed `±52°` spread around the neck midpoint, and tight inner curvature radii where $r_{\text{offset}} > R_{\text{curvature}}$ are not resolved via analytical cusp/loop trimming before boolean cleanup.
5. **Open-chain Hobby splines only & no font export**: `solve_hobby_chain` currently handles open chains only (no closed-loop cyclic tridiagonal solver), and the prototype writes SVG only (no UFO/GLIF or direct `fontTools` pen export).

## Quick Verification

Run the prototype unit tests and render the three original example specs:

```bash
cd research-baseline/prototype
pip install -e ".[eval]"
pytest -q
dens-ligature render-all examples/ -o /tmp/deplume-examples --with-debug
```

Run the benchmark pipeline on any user-supplied raster image (example):

```bash
cd research-baseline/benchmark/scripts
python3 prepare_reference.py --input /path/to/glyph.png --out-dir /tmp/bench/ref --mode luma
python3 run_baselines.py --workdir /tmp/bench
python3 compare_all.py --workdir /tmp/bench
```
