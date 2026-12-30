#!/usr/bin/env python3
"""Shared alignment-strict rendering, scoring, and geometry-counting utilities."""

from __future__ import annotations

import argparse
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from skimage.measure import find_contours
from svgpathtools import parse_path


def load_ref_alpha(ref_alpha_path: Path) -> np.ndarray:
    return np.load(ref_alpha_path).astype(np.float64)


def render_svg_alpha(svg_path: Path, width: int, height: int) -> np.ndarray:
    """Render an SVG (same coordinate frame as reference) via CairoSVG to ink alpha in [0, 1]."""
    png_bytes = cairosvg.svg2png(
        url=str(svg_path),
        output_width=width,
        output_height=height,
        background_color="#ffffff",
    )
    im = Image.open(io.BytesIO(png_bytes)).convert("L")
    arr = np.asarray(im, dtype=np.float64)
    if arr.shape != (height, width):
        raise ValueError(f"Unexpected render shape {arr.shape} (expected {(height, width)}) for {svg_path}")
    return np.clip((255.0 - arr) / 255.0, 0.0, 1.0)


def sample_isocontour_points(alpha: np.ndarray, level: float = 0.5, step_px: float = 0.5) -> np.ndarray:
    """Extract subpixel marching-squares isocontours and resample uniformly by arc length."""
    contours = find_contours(alpha, level=level)
    pts_all = []
    for c in contours:
        if len(c) < 2:
            continue
        diffs = np.diff(c, axis=0)
        seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
        total = float(seg_lens.sum())
        if total < 1e-6:
            continue
        cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
        n_samp = max(2, int(np.ceil(total / step_px)))
        s_grid = np.linspace(0.0, total, n_samp, endpoint=False)
        ys = np.interp(s_grid, cum, c[:, 0])
        xs = np.interp(s_grid, cum, c[:, 1])
        pts_all.append(np.column_stack([xs, ys]))
    if not pts_all:
        return np.empty((0, 2), dtype=np.float64)
    return np.vstack(pts_all)


def symmetric_boundary_distances(ref_alpha: np.ndarray, cand_alpha: np.ndarray, level: float = 0.5) -> dict:
    """Compute symmetric mean, p95, and max Euclidean boundary distance in pixels."""
    p_ref = sample_isocontour_points(ref_alpha, level=level)
    p_cand = sample_isocontour_points(cand_alpha, level=level)
    if len(p_ref) == 0 or len(p_cand) == 0:
        nan = float("nan")
        return {"mean": nan, "p95": nan, "max": nan, "ref_to_cand_mean": nan, "cand_to_ref_mean": nan}
    d_rc, _ = cKDTree(p_cand).query(p_ref)
    d_cr, _ = cKDTree(p_ref).query(p_cand)
    both = np.concatenate([d_rc, d_cr])
    return {
        "mean": float(both.mean()),
        "p95": float(np.percentile(both, 95)),
        "max": float(both.max()),
        "ref_to_cand_mean": float(d_rc.mean()),
        "cand_to_ref_mean": float(d_cr.mean()),
    }


def count_svg_geometry(svg_path: Path) -> dict:
    """Count subpaths (contours), segments, on-curve anchors, and off-curve control points."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    contours = lines = cubics = quads = arcs = 0
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "path":
            d = elem.attrib.get("d", "").strip()
            if not d:
                continue
            subpaths = re.findall(r"[Mm]", d)
            contours += max(1, len(subpaths))
            try:
                p = parse_path(d)
                for seg in p:
                    cname = type(seg).__name__
                    if cname == "Line":
                        if abs(seg.end - seg.start) > 1e-6:
                            lines += 1
                    elif cname == "CubicBezier":
                        cubics += 1
                    elif cname == "QuadraticBezier":
                        quads += 1
                    elif cname == "Arc":
                        arcs += 1
            except Exception:
                pass
        elif tag in ("circle", "ellipse"):
            contours += 1
            cubics += 4
        elif tag == "polygon":
            contours += 1
    segs = lines + cubics + quads + arcs
    off_curve = 2 * cubics + quads
    return {
        "contours": contours,
        "segments": segs,
        "cubics": cubics,
        "lines": lines,
        "quads": quads,
        "on_curve_est": segs,
        "off_curve": off_curve,
        "total_ctrl_pts": segs + off_curve,
    }


def score_candidate(ref_alpha: np.ndarray, cand_alpha: np.ndarray) -> dict:
    """Compute overlap, normalized XOR, boundary distance, and threshold-sensitivity metrics."""
    ref_05 = ref_alpha >= 0.5
    cand_05 = cand_alpha >= 0.5
    inter = int((ref_05 & cand_05).sum())
    union = int((ref_05 | cand_05).sum())
    xor = int((ref_05 ^ cand_05).sum())
    ref_area = int(ref_05.sum())
    cand_area = int(cand_05.sum())
    excess = int((cand_05 & ~ref_05).sum())
    missing = int((ref_05 & ~cand_05).sum())

    iou_05 = inter / union if union > 0 else 0.0
    norm_xor_05 = xor / ref_area if ref_area > 0 else float("nan")

    soft_inter = float(np.minimum(ref_alpha, cand_alpha).sum())
    soft_union = float(np.maximum(ref_alpha, cand_alpha).sum())
    soft_iou = soft_inter / soft_union if soft_union > 0 else 0.0
    soft_l1_norm = float(np.abs(ref_alpha - cand_alpha).sum() / max(float(ref_alpha.sum()), 1e-9))

    def bin_iou(thr: float) -> float:
        r = ref_alpha >= thr
        c = cand_alpha >= thr
        u = int((r | c).sum())
        return int((r & c).sum()) / u if u > 0 else 0.0

    bd_05 = symmetric_boundary_distances(ref_alpha, cand_alpha, level=0.5)
    bd_03 = symmetric_boundary_distances(ref_alpha, cand_alpha, level=0.3)
    bd_07 = symmetric_boundary_distances(ref_alpha, cand_alpha, level=0.7)

    return {
        "iou_05": iou_05,
        "soft_iou": soft_iou,
        "iou_03": bin_iou(0.3),
        "iou_07": bin_iou(0.7),
        "norm_xor_05": norm_xor_05,
        "soft_l1_norm": soft_l1_norm,
        "bd_mean_px": bd_05["mean"],
        "bd_p95_px": bd_05["p95"],
        "bd_max_px": bd_05["max"],
        "bd_mean_03_07_span_px": abs(bd_03["mean"] - bd_07["mean"]),
        "ref_area_px": ref_area,
        "cand_area_px": cand_area,
        "excess_px": excess,
        "missing_px": missing,
    }


def compute_reference_aa_uncertainty(ref_alpha: np.ndarray) -> dict:
    """Measure the intrinsic antialiasing width between alpha=0.3 and alpha=0.7 contours."""
    p03 = sample_isocontour_points(ref_alpha, level=0.3)
    p07 = sample_isocontour_points(ref_alpha, level=0.7)
    d1, _ = cKDTree(p07).query(p03)
    d2, _ = cKDTree(p03).query(p07)
    both = np.concatenate([d1, d2])
    r03 = ref_alpha >= 0.3
    r07 = ref_alpha >= 0.7
    return {
        "ref_03_vs_07_iou": int((r03 & r07).sum()) / max(int((r03 | r07).sum()), 1),
        "ref_03_vs_07_norm_xor": int((r03 ^ r07).sum()) / max(int((ref_alpha >= 0.5).sum()), 1),
        "ref_03_vs_07_bd_mean_px": float(both.mean()),
        "ref_03_vs_07_bd_p95_px": float(np.percentile(both, 95)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Score one or more candidate SVGs against ref_alpha.npy.")
    parser.add_argument("--ref-alpha", type=Path, required=True, help="Path to ref_alpha.npy.")
    parser.add_argument("svgs", type=Path, nargs="+", help="Candidate SVG files to score.")
    args = parser.parse_args()

    ref = load_ref_alpha(args.ref_alpha)
    h, w = ref.shape
    print("=== Reference AA Uncertainty (alpha=0.3 vs 0.7) ===")
    print(json.dumps(compute_reference_aa_uncertainty(ref), indent=2))
    print(f"\n{'Candidate':28s} {'IoU@.5':>7s} {'SoftIoU':>7s} {'XOR/Ref':>7s} {'BDmean':>6s} {'BDp95':>6s} {'Cnt':>3s} {'Seg':>4s} {'Ctrl':>4s}")
    for p in args.svgs:
        cand = render_svg_alpha(p, w, h)
        sc = score_candidate(ref, cand)
        gc = count_svg_geometry(p)
        print(
            f"{p.stem:28s} {sc['iou_05']:7.4f} {sc['soft_iou']:7.4f} {sc['norm_xor_05']:7.4f} "
            f"{sc['bd_mean_px']:6.3f} {sc['bd_p95_px']:6.3f} {gc['contours']:3d} {gc['segments']:4d} {gc['total_ctrl_pts']:4d}"
        )


if __name__ == "__main__":
    main()
