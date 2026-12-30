# Parametric Stroke & Terminal Prototype

Exploratory Python package captured as baseline input for `deplume`.

Implements:
- Hobby (1986) $G^2$ cubic Bézier splines with `"smooth"`, `"corner"`, `"line"`, explicit tangents, and tensions (`dens_ligature.geometry`)
- Elliptical broad-nib calligraphic pen (`CalligraphicPen`)
- $C^2$ natural cubic-spline asymmetric left/right width modulation (`wl`, `wr`) and global continuous cubic offset fitting (`dens_ligature.stroke`)
- Integrated $G^1$ tangent-blended teardrop/ball terminals spliced directly into stroke contours (`TerminalSpec(kind="teardrop")`)
- Named shared joins, `skia-pathops` boolean union, SVG + diagnostic rendering, and same-grid evaluation/curvature metrics (`dens_ligature.model`, `dens_ligature.evaluate`, `dens_ligature.cli`)

## Usage

```bash
pip install -e ".[eval]"
pytest -q
dens-ligature render-all examples/ -o out/ --with-debug
```

See `../README.md` for full empirical findings, limitations, and benchmark provenance.
