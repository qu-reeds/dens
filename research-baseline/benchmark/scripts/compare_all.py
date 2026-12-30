#!/usr/bin/env python3
"""Evaluate every candidate SVG in `<workdir>/candidates/`, export CSV/JSON summary tables,
and render side-by-side comparison contact sheets with two-colour error maps.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from skimage.measure import find_contours

from eval_metrics import (
    compute_reference_aa_uncertainty,
    count_svg_geometry,
    load_ref_alpha,
    render_svg_alpha,
    score_candidate,
)


def make_error_map_rgb(ref_alpha: np.ndarray, cand_alpha: np.ndarray) -> np.ndarray:
    """Two-colour error map: excess ink = crimson (#e11d48), missing ink = cobalt (#2563eb),
    correct overlap = charcoal (#2a2a2e), background = light gray (#f6f6f6).
    """
    h, w = ref_alpha.shape
    ref_b = ref_alpha >= 0.5
    cand_b = cand_alpha >= 0.5
    rgb = np.full((h, w, 3), 246, dtype=np.uint8)
    diff = cand_alpha - ref_alpha
    aa_excess = (~(cand_b & ~ref_b)) & (~(ref_b & ~cand_b)) & (diff > 0.15)
    aa_miss = (~(cand_b & ~ref_b)) & (~(ref_b & ~cand_b)) & (diff < -0.15)
    rgb[aa_excess] = (253, 212, 220)
    rgb[aa_miss] = (212, 228, 253)
    rgb[ref_b & cand_b] = (42, 42, 46)
    rgb[cand_b & ~ref_b] = (225, 29, 72)
    rgb[ref_b & ~cand_b] = (37, 99, 235)
    return rgb


def make_overlay_array(ref_alpha: np.ndarray, cand_alpha: np.ndarray) -> np.ndarray:
    h, w = ref_alpha.shape
    fig, ax = plt.subplots(figsize=(w / 100.0, h / 100.0), dpi=100)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    bg = np.clip(1.0 - 0.18 * ref_alpha, 0.0, 1.0)
    ax.imshow(bg, cmap="gray", vmin=0.0, vmax=1.0, origin="upper")
    for c in find_contours(ref_alpha, 0.5):
        ax.plot(c[:, 1], c[:, 0], color="#0891b2", linewidth=1.35, alpha=0.95)
    for c in find_contours(cand_alpha, 0.5):
        ax.plot(c[:, 1], c[:, 0], color="#db2777", linewidth=1.15, alpha=0.95)
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis("off")
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return buf


def render_contact_sheet(
    rows: list[dict],
    ref_rgb: np.ndarray,
    ref_alpha: np.ndarray,
    title: str,
    out_png: Path,
) -> None:
    if not rows:
        return
    nrows = len(rows)
    fig, axes = plt.subplots(nrows, 4, figsize=(17.0, 2.75 * nrows + 1.1), dpi=140, squeeze=False)
    col_titles = [
        "Reference (Original)",
        "Reconstruction (Same Grid)",
        "Contour Overlay (Teal=Ref, Magenta=Cand)",
        "Error Map (Red=Excess, Blue=Missing)",
    ]
    for c_idx, ct in enumerate(col_titles):
        axes[0, c_idx].set_title(ct, fontsize=10, fontweight="bold", pad=8)

    for r_idx, item in enumerate(rows):
        cand_alpha = item["_cand_alpha"]
        sc = item["_score"]
        gc = item["_geom"]
        cand_gray = np.clip(np.round((1.0 - cand_alpha) * 255.0), 0, 255).astype(np.uint8)
        overlay = make_overlay_array(ref_alpha, cand_alpha)
        err_rgb = make_error_map_rgb(ref_alpha, cand_alpha)

        axes[r_idx, 0].imshow(ref_rgb)
        axes[r_idx, 1].imshow(cand_gray, cmap="gray", vmin=0, vmax=255)
        axes[r_idx, 2].imshow(overlay)
        axes[r_idx, 3].imshow(err_rgb)

        label = (
            f"{item['id']}\n"
            f"IoU={sc['iou_05']:.4f} | BD={sc['bd_mean_px']:.2f}/{sc['bd_p95_px']:.2f}px\n"
            f"{gc['contours']}c / {gc['segments']}seg / {gc['total_ctrl_pts']}pt"
        )
        axes[r_idx, 0].set_ylabel(label, fontsize=8.5, fontweight="bold", rotation=0, labelpad=10, ha="right", va="center")
        for c_idx in range(4):
            axes[r_idx, c_idx].set_xticks([])
            axes[r_idx, c_idx].set_yticks([])

    fig.suptitle(title, fontsize=12.5, fontweight="bold", y=0.995)
    fig.subplots_adjust(left=0.20, right=0.99, top=0.955, bottom=0.015, wspace=0.06, hspace=0.10)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved contact sheet: {out_png}")


def discover_candidates(workdir: Path) -> list[dict]:
    cand_root = workdir / "candidates"
    groups = [
        ("baselines", "Outline Baselines"),
        ("img2bez", "Typography Fitting"),
        ("stroke_recon", "Stroke Reconstruction"),
        ("parametric", "Parametric Engines"),
    ]
    found = []
    for subdir, group_name in groups:
        d = cand_root / subdir
        if not d.exists():
            continue
        for svg_path in sorted(d.glob("*.svg")):
            if svg_path.name.endswith(".raw.svg"):
                continue
            found.append({
                "id": svg_path.stem,
                "group": group_name,
                "svg": svg_path,
            })
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description="Score all candidate SVGs and render contact sheets.")
    parser.add_argument("--workdir", type=Path, required=True, help="Experiment working directory.")
    args = parser.parse_args()

    ref_alpha = load_ref_alpha(args.workdir / "ref/ref_alpha.npy")
    height, width = ref_alpha.shape
    ref_rgb = np.asarray(Image.open(args.workdir / "ref/ref_rgb.png").convert("RGB"))
    aa_unc = compute_reference_aa_uncertainty(ref_alpha)

    results_dir = args.workdir / "results"
    sheets_dir = results_dir / "sheets"
    results_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir.mkdir(parents=True, exist_ok=True)

    candidates = discover_candidates(args.workdir)
    if not candidates:
        raise FileNotFoundError(f"No candidate SVGs found under {args.workdir / 'candidates'}")

    evaluated = []
    csv_rows = []
    for item in candidates:
        cand_alpha = render_svg_alpha(item["svg"], width, height)
        sc = score_candidate(ref_alpha, cand_alpha)
        gc = count_svg_geometry(item["svg"])
        item["_cand_alpha"] = cand_alpha
        item["_score"] = sc
        item["_geom"] = gc
        evaluated.append(item)
        csv_rows.append({
            "id": item["id"],
            "group": item["group"],
            "iou_05": round(sc["iou_05"], 5),
            "soft_iou": round(sc["soft_iou"], 5),
            "iou_03": round(sc["iou_03"], 5),
            "iou_07": round(sc["iou_07"], 5),
            "norm_xor_05": round(sc["norm_xor_05"], 5),
            "soft_l1_norm": round(sc["soft_l1_norm"], 5),
            "bd_mean_px": round(sc["bd_mean_px"], 4),
            "bd_p95_px": round(sc["bd_p95_px"], 4),
            "bd_max_px": round(sc["bd_max_px"], 4),
            "svg_contours": gc["contours"],
            "svg_segments": gc["segments"],
            "svg_off_curve": gc["off_curve"],
            "svg_total_pts": gc["total_ctrl_pts"],
            "excess_px": sc["excess_px"],
            "missing_px": sc["missing_px"],
            "svg_path": str(item["svg"].relative_to(args.workdir)),
        })

    csv_path = results_dir / "comparison_table.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    json_out = {"reference_aa_uncertainty": aa_unc, "candidates": csv_rows}
    (results_dir / "comparison_results.json").write_text(json.dumps(json_out, indent=2) + "\n")

    render_contact_sheet(
        evaluated,
        ref_rgb,
        ref_alpha,
        f"Vector Reconstruction Comparison ({width}x{height}, Zero Warping)",
        sheets_dir / "contact_sheet_all.png",
    )
    print(f"Wrote {csv_path} ({len(csv_rows)} candidates)")


if __name__ == "__main__":
    main()
