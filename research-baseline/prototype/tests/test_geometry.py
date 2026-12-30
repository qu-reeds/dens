"""Unit tests for Hobby G2 spline exactness, S-wave curvature continuity, teardrop G1 continuity, and example rendering."""

import math
from pathlib import Path

from dens_ligature.evaluate import curvature_discipline
from dens_ligature.geometry import CalligraphicPen, SpineKnot, solve_hobby_spline
from dens_ligature.model import LigatureSpec, render_debug_svg, render_svg
from dens_ligature.stroke import StrokeSpec, TerminalSpec, expand_stroke

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def test_hobby_quarter_and_semicircle_exactness():
    for step in (math.pi / 4, math.pi / 2):
        angles = [k * step for k in range(int(round(math.pi / step)) + 1)]
        knots = [SpineKnot(100 + 80 * math.cos(a), 100 + 80 * math.sin(a)) for a in angles]
        segs = solve_hobby_spline(knots)
        assert len(segs) == len(angles) - 1
        max_err = max(abs(abs(s.point(0.5) - (100 + 100j)) - 80.0) for s in segs)
        assert max_err < 1e-4


def test_hobby_s_wave_g2_continuity():
    """Verify positive-definite Hobby solver maintains G2 continuity across an inflection."""
    knots = [
        SpineKnot(0, 100),
        SpineKnot(80, 40),
        SpineKnot(180, 60),
        SpineKnot(280, 140),
        SpineKnot(360, 100),
    ]
    segs = solve_hobby_spline(knots)
    assert len(segs) == 4
    for i in range(len(segs) - 1):
        s0, s1 = segs[i], segs[i + 1]
        d1_a, d2_a = s0.deriv(1.0), s0.deriv2(1.0)
        d1_b, d2_b = s1.deriv(0.0), s1.deriv2(0.0)
        k_a = (d1_a.real * d2_a.imag - d1_a.imag * d2_a.real) / (abs(d1_a) ** 3)
        k_b = (d1_b.real * d2_b.imag - d1_b.imag * d2_b.real) / (abs(d1_b) ** 3)
        # Mock-curvature Hobby G2 holds tightly across smooth inflections
        assert abs(k_a - k_b) < 2.5e-3


def test_calligraphic_pen_contrast_directionality():
    pen = CalligraphicPen(vertical=40.0, contrast=0.40, angle_deg=-28.0)
    # Along nib axis (-28 deg) is thinnest; perpendicular (+62 deg) is thickest
    th = math.radians(-28.0)
    h_along = pen.half_width(math.cos(th), math.sin(th))
    h_across = pen.half_width(-math.sin(th), math.cos(th))
    assert abs((h_along / h_across) - 0.40) < 1e-6


def test_teardrop_terminal_g1_continuity():
    pen = CalligraphicPen(vertical=36.0, contrast=0.40, angle_deg=-28.0)
    st = StrokeSpec(
        name="teardrop_test",
        knots=[
            SpineKnot(100, 300, wl=0.6, wr=0.6),
            SpineKnot(160, 230, wl=0.6, wr=0.6),
            SpineKnot(220, 160, wl=0.65, wr=0.65),
        ],
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="teardrop", cx=246, cy=122, rx=24, ry=30, angle_deg=18),
    )
    contour, _ = expand_stroke(st, pen)
    breaks = []
    for i in range(len(contour)):
        t0 = contour[i - 1].unit_tangent(1.0)
        t1 = contour[i].unit_tangent(0.0)
        deg = math.degrees(math.acos(max(-1.0, min(1.0, t0.real * t1.real + t0.imag * t1.imag))))
        if deg > 2.5:
            breaks.append(deg)
    # Only the 2 corners of the flat start cap should break G1
    assert len(breaks) == 2


def test_example_specs_render_clean_svgs():
    specs = sorted(EXAMPLES_DIR.glob("*.json"))
    assert len(specs) == 3
    for sp in specs:
        spec = LigatureSpec.load(sp)
        svg = render_svg(spec)
        dbg = render_debug_svg(spec)
        assert svg.startswith("<?xml")
        assert '<path d="M' in svg
        assert dbg.startswith("<?xml")
        curv = curvature_discipline(svg)
        assert curv["contours"] >= 1
        assert curv["dk_median"] < 0.005


if __name__ == "__main__":
    tests = [
        test_hobby_quarter_and_semicircle_exactness,
        test_hobby_s_wave_g2_continuity,
        test_calligraphic_pen_contrast_directionality,
        test_teardrop_terminal_g1_continuity,
        test_example_specs_render_clean_svgs,
    ]
    for fn in tests:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"All {len(tests)} tests passed.")

