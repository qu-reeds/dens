"""Standalone parametric calligraphic ligature generator."""

from .geometry import CalligraphicPen, CubicSeg, SpineKnot, solve_hobby_spline
from .model import LigatureSpec, build_ligature_paths, render_debug_svg, render_svg
from .stroke import StrokeSpec, TerminalSpec, expand_stroke

__all__ = [
    "CalligraphicPen",
    "CubicSeg",
    "LigatureSpec",
    "SpineKnot",
    "StrokeSpec",
    "TerminalSpec",
    "build_ligature_paths",
    "expand_stroke",
    "render_debug_svg",
    "render_svg",
    "solve_hobby_spline",
]
