# Proposed General-Purpose Additions for Deplume

While designing single-trajectory open wordmarks directly on `lmmx/deplume` (`research/contour-first`, commit `e6c7b2d1175871f46fc722e23036122ee1c69304`), we kept Deplume `master` and `research/contour-first` completely untouched and worked around two small general-purpose gaps in our local scripts. Both would benefit any single-stroke synthesis or calligraphic design workflow in Deplume:

## 1. Configurable `fill_rule` (Default `"nonzero"`) in `deplume.render.document_to_svg`

**Observed issue:** `src/deplume/render.py:97` currently hardcodes `fill-rule="evenodd"` on every expanded `<path>`:

```python
lines.append(
    f'  <path id="{exp.stroke_id}" data-group="{exp.group}" d="{d}" '
    f'fill="{fill}" fill-opacity="{opacity}" fill-rule="evenodd"/>'
)
```

For a single open `StrokeSpec` (`closed=False`) that crosses itself (e.g., continuous coils, figure-8 flourishes, or single-stroke calligraphic ligatures), `expand_stroke` emits one consistently oriented closed boundary contour whose self-overlap regions have winding number `±2`. Under `fill-rule="evenodd"`, every self-crossing punches a white diamond hole (`741–873 px²` of missing ink across our three `dens` wordmarks).

Meanwhile, for `closed=True` loops, `expand_stroke` already reverses the inner contour (`right_rev` at `src/deplume/stroke.py:408`), so the interior counter has winding number `0` under `fill-rule="nonzero"` as well.

**Proposed change:** Add `fill_rule: Literal["nonzero", "evenodd"] = "nonzero"` to `document_to_svg` (and propagate through `render_document_rgb` / `render_document_alpha`), defaulting to `"nonzero"` for open strokes so self-crossing trajectories render as solid ink without breaking closed-loop holes.

## 2. Single-Stroke Continuity & Inner-Offset Ratio Audit Helper

**Observed need:** When editing or synthesizing high-curvature single-stroke paths (`expand_stroke`), `stroke.py:383-386` silently clamps inner offsets at `0.88 / |kappa|` to prevent bowties, which can introduce subtle visual pinches if the designer does not notice clamping occurred.

**Proposed change:** Expose a lightweight `audit_expanded_stroke(stroke, exp)` helper (e.g., in `deplume.stroke` or `deplume.evaluate`) returning:
- max smooth-knot position, tangent-angle, and curvature jumps ($\Delta P$, $\Delta\theta$, $\Delta\kappa$),
- peak inner-offset curvature ratio $\max_u (h_{\text{in}}(u) \cdot |\kappa(u)|)$ and clamped-sample count,
- transverse spine self-crossings with crossing angles, and
- unexpected outline segment tangent kinks outside terminals and explicit `corner` knots.

This turns high-magnification bowtie/pinch inspection into a fast, repeatable automated check for any editable `.deplume.json` document.
