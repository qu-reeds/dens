#!/usr/bin/env python3
"""Render a multi-scale contact sheet for procedural example LigatureSpec JSON files."""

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

from dens_ligature.evaluate import curvature_discipline, render_svg_alpha
from dens_ligature.model import LigatureSpec, render_debug_svg, render_svg

PROTO_ROOT = Path(__file__).resolve().parent.parent


def svg_str_to_rgb(svg_text: str, out_w: int, out_h: int, bg: str = "#ffffff") -> np.ndarray:
    png = cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), output_width=out_w, output_height=out_h, background_color=bg)
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Render contact sheet of procedural example specs.")
    parser.add_argument("--examples-dir", type=Path, default=PROTO_ROOT / "examples")
    parser.add_argument("--out-png", type=Path, default=PROTO_ROOT / "out/examples_contact_sheet.png")
    args = parser.parse_args()

    spec_paths = sorted(args.examples_dir.glob("*.json"))
    if not spec_paths:
        raise SystemExit(f"No JSON specs found in {args.examples_dir}")

    fig, axes = plt.subplots(
        len(spec_paths), 3, figsize=(16.0, 4.1 * len(spec_paths)), dpi=150, facecolor="white",
        gridspec_kw={"width_ratios": [1.3, 1.3, 0.9]},
    )
    if len(spec_paths) == 1:
        axes = np.array([axes])

    for c_idx, ch in enumerate(["Clean Vector Silhouette", "Spines, Asym wl/wr & Joins", "Multi-Scale & Stats"]):
        axes[0, c_idx].set_title(ch, fontsize=11, fontweight="bold", pad=10)

    stats = []
    for r_idx, sp in enumerate(spec_paths):
        spec = LigatureSpec.load(sp)
        svg_text = render_svg(spec, fit_tol=0.10)
        dbg_text = render_debug_svg(spec, fit_tol=0.10)
        w, h = spec.width, spec.height

        bw = svg_str_to_rgb(svg_text, w, h, "#ffffff")
        dbg = svg_str_to_rgb(dbg_text, w * 2, h * 2, "#ffffff")
        alpha = render_svg_alpha(svg_text, w, h)
        ys, xs = np.where(alpha >= 0.5)
        bw_px = int(xs.max() - xs.min() + 1)
        bh_px = int(ys.max() - ys.min() + 1)
        aspect = bw_px / max(bh_px, 1)
        curv = curvature_discipline(svg_text)
        stats.append({"name": spec.name, "ink_wh": [bw_px, bh_px], "aspect": round(aspect, 3), "curve_discipline": curv})

        axes[r_idx, 0].imshow(bw)
        axes[r_idx, 1].imshow(dbg)

        card_h, card_w = 500, 460
        card = np.full((card_h, card_w, 3), 250, dtype=np.uint8)
        tight = bw[max(0, ys.min() - 12):min(h, ys.max() + 12), max(0, xs.min() - 12):min(w, xs.max() + 12)]
        pil_tight = Image.fromarray(tight)
        y_cur = 22
        for tw in (280, 150, 76):
            th = max(12, int(round(tw * tight.shape[0] / tight.shape[1])))
            rs = np.asarray(pil_tight.resize((tw, th), Image.Resampling.LANCZOS))
            x0 = (card_w - tw) // 2
            if y_cur + th < card_h - 110:
                card[y_cur:y_cur + th, x0:x0 + tw] = rs
                y_cur += th + 24

        axes[r_idx, 2].imshow(card)
        stat_txt = (
            f"Ink: {bw_px}x{bh_px} px ({aspect:.2f}:1)\n"
            f"{len(spec.strokes)} strokes · {sum(len(s.knots) for s in spec.strokes)} knots · {len(spec.joins)} joins\n"
            f"SVG: {curv['contours']} contours · {curv['segments']} segs\n"
            f"|dk| med={curv['dk_median']:.5f}, p90={curv['dk_p90']:.5f}"
        )
        axes[r_idx, 2].text(
            0.5, 0.05, stat_txt, transform=axes[r_idx, 2].transAxes,
            ha="center", va="bottom", fontsize=8.5, family="monospace",
            bbox=dict(boxstyle="round,pad=0.35", fc="#f4f4f5", ec="#a1a1aa", lw=0.8),
        )
        for c_idx in range(3):
            axes[r_idx, c_idx].set_xticks([])
            axes[r_idx, c_idx].set_yticks([])
            for spine in axes[r_idx, c_idx].spines.values():
                spine.set_edgecolor("#cccccc")
                spine.set_linewidth(0.8)
        axes[r_idx, 0].set_ylabel(spec.name, fontsize=9.5, fontweight="bold", rotation=0, labelpad=14, ha="right", va="center")

    fig.subplots_adjust(left=0.18, right=0.99, top=0.92, bottom=0.02, wspace=0.06, hspace=0.14)
    args.out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_png, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {args.out_png}")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
