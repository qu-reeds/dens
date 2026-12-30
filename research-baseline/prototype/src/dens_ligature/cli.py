"""Standalone CLI for rendering and evaluating parametric calligraphic ligatures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluate import compare_alphas, curvature_discipline, render_svg_alpha
from .model import LigatureSpec, render_debug_svg, render_svg


def cmd_render(args: argparse.Namespace) -> None:
    spec = LigatureSpec.load(args.spec)
    svg = render_svg(spec, fill=args.fill, background=args.background, fit_tol=args.fit_tol)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg)
    print(f"Wrote {out}")
    if args.debug_svg:
        dbg = Path(args.debug_svg)
        dbg.parent.mkdir(parents=True, exist_ok=True)
        dbg.write_text(render_debug_svg(spec, fit_tol=args.fit_tol))
        print(f"Wrote {dbg}")


def cmd_render_all(args: argparse.Namespace) -> None:
    spec_dir = Path(args.spec_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for sp in sorted(spec_dir.glob("*.json")):
        spec = LigatureSpec.load(sp)
        svg = render_svg(spec, fill=args.fill, background=args.background, fit_tol=args.fit_tol)
        (out_dir / f"{sp.stem}.svg").write_text(svg)
        if args.with_debug:
            (out_dir / f"{sp.stem}_spines.svg").write_text(render_debug_svg(spec, fit_tol=args.fit_tol))
        print(f"Rendered {sp.name} -> {out_dir / (sp.stem + '.svg')}")


def cmd_evaluate(args: argparse.Namespace) -> None:
    spec = LigatureSpec.load(args.spec)
    svg = render_svg(spec, fit_tol=args.fit_tol)
    cand_a = render_svg_alpha(svg, spec.width, spec.height)
    ref_a = render_svg_alpha(Path(args.ref), spec.width, spec.height)
    scores = compare_alphas(ref_a, cand_a)
    curv = curvature_discipline(svg)
    report = {"spec": str(args.spec), "ref": str(args.ref), "metrics": scores, "curve_discipline": curv}
    print(json.dumps(report, indent=2))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="dens-ligature", description="Parametric calligraphic ligature generator.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ren = sub.add_parser("render", help="Render one JSON ligature spec to SVG.")
    p_ren.add_argument("spec", help="Path to JSON parameter file.")
    p_ren.add_argument("-o", "--output", required=True, help="Output SVG file path.")
    p_ren.add_argument("--debug-svg", default=None, help="Optional diagnostic SVG with spines/widths/joins.")
    p_ren.add_argument("--fill", default="#000000")
    p_ren.add_argument("--background", default=None)
    p_ren.add_argument("--fit-tol", type=float, default=0.12)
    p_ren.set_defaults(func=cmd_render)

    p_all = sub.add_parser("render-all", help="Render all JSON specs in a directory to SVGs.")
    p_all.add_argument("spec_dir", help="Directory containing *.json specs.")
    p_all.add_argument("-o", "--output-dir", required=True, help="Output directory for SVGs.")
    p_all.add_argument("--with-debug", action="store_true", help="Also write *_spines.svg diagnostic SVGs.")
    p_all.add_argument("--fill", default="#000000")
    p_all.add_argument("--background", default=None)
    p_all.add_argument("--fit-tol", type=float, default=0.12)
    p_all.set_defaults(func=cmd_render_all)

    p_ev = sub.add_parser("evaluate", help="Compare a JSON spec against a reference SVG.")
    p_ev.add_argument("spec", help="Path to JSON parameter file.")
    p_ev.add_argument("--ref", required=True, help="Reference SVG path (same dimensions).")
    p_ev.add_argument("--fit-tol", type=float, default=0.12)
    p_ev.set_defaults(func=cmd_evaluate)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
