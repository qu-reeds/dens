#!/usr/bin/env python3
"""Render side-by-side comparison of a reference SVG and generated parametric SVG,
including two-color error map, spine/width diagnostic view, and metrics banner.
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import cairosvg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from skimage.measure import find_contours

from dens_ligature.evaluate import compare_alphas, curvature_discipline, make_error_map, render_svg_alpha
from dens_ligature.model import LigatureSpec, render_debug_svg, render_svg


def main() -> None:
    parser = argparse.ArgumentParser(description="Render comparison sheet for a fitted parametric spec vs reference SVG.")
    parser.add_argument("--spec", type=Path, required=True, help="Parametric LigatureSpec JSON.")
    parser.add_argument("--ref-svg", type=Path, required=True, help="Reference SVG (same width/height).")
    parser.add_argument("--out-png", type=Path, required=True, help="Output PNG path.")
    parser.add_argument("--orig-img", type=Path, default=None, help="Optional original raster reference PNG.")
    args = parser.parse_args()

    spec = LigatureSpec.load(args.spec)
    w, h = spec.width, spec.height
    gen_svg = render_svg(spec, fit_tol=0.08)
    dbg_svg = render_debug_svg(spec, fit_tol=0.08)

    ref_alpha = render_svg_alpha(args.ref_svg, w, h)
    gen_alpha = render_svg_alpha(gen_svg, w, h)
    dbg_bytes = cairosvg.svg2png(bytestring=dbg_svg.encode("utf-8"), output_width=w * 2, output_height=h * 2, background_color="#ffffff")
    dbg_rgb = np.asarray(Image.open(io.BytesIO(dbg_bytes)).convert("RGB"))

    sc = compare_alphas(ref_alpha, gen_alpha)
    curv = curvature_discipline(gen_svg)
    ref_gray = np.clip(np.round((1.0 - ref_alpha) * 255.0), 0, 255).astype(np.uint8)
    gen_gray = np.clip(np.round((1.0 - gen_alpha) * 255.0), 0, 255).astype(np.uint8)
    err_rgb = make_error_map(ref_alpha, gen_alpha)

    panels = []
    if args.orig_img is not None and args.orig_img.exists():
        panels.append(("Original Raster Reference", np.asarray(Image.open(args.orig_img).convert("RGB")), None))
    panels.extend([
        ("Reference SVG Outline", ref_gray, "gray"),
        ("Generated Parametric SVG", gen_gray, "gray"),
        ("Error Map (Red=Excess, Blue=Missing)", err_rgb, None),
        ("Editable Spines, Asym wl/wr & Joins", dbg_rgb, None),
    ])

    fig, axes = plt.subplots(1, len(panels), figsize=(4.4 * len(panels), 4.6), dpi=160, facecolor="white")
    for ax, (title, img, cmap) in zip(axes, panels):
        ax.imshow(img, cmap=cmap, vmin=0 if cmap else None, vmax=255 if cmap else None)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=6)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#cccccc")
            sp.set_linewidth(0.8)

    banner = (
        f"{spec.name}  |  Pen(v={spec.pen.vertical:.1f}, c={spec.pen.contrast:.3f}, angle={spec.pen.angle_deg:.1f} deg)\n"
        f"IoU@0.5={sc['iou_05']:.4f} · SoftIoU={sc['soft_iou']:.4f} · XOR/Ref={sc['norm_xor_05']:.4f} · "
        f"BD mean={sc['bd_mean_px']:.3f}px, p95={sc['bd_p95_px']:.3f}px · "
        f"{curv['segments']} segs, |dk| med={curv['dk_median']:.5f}, p90={curv['dk_p90']:.5f}"
    )
    fig.suptitle(banner, fontsize=10.5, fontweight="bold", y=0.98)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.80, bottom=0.03, wspace=0.06)
    args.out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_png, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {args.out_png}")
    print(json.dumps({"metrics": sc, "curve_discipline": curv}, indent=2))


if __name__ == "__main__":
    main()
