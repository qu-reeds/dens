"""Strict same-grid SVG evaluation, curvature discipline checks, and error maps."""

from __future__ import annotations

import io
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from skimage.measure import find_contours


def render_svg_alpha(svg_source: Path | str, width: int, height: int) -> np.ndarray:
    """Render SVG file path or SVG XML string via CairoSVG to continuous ink alpha in [0, 1]."""
    if isinstance(svg_source, Path) or (isinstance(svg_source, str) and not svg_source.lstrip().startswith("<")):
        png_bytes = cairosvg.svg2png(
            url=str(svg_source),
            output_width=width,
            output_height=height,
            background_color="#ffffff",
        )
    else:
        png_bytes = cairosvg.svg2png(
            bytestring=svg_source.encode("utf-8"),
            output_width=width,
            output_height=height,
            background_color="#ffffff",
        )
    arr = np.asarray(Image.open(io.BytesIO(png_bytes)).convert("L"), dtype=np.float64)
    return np.clip((255.0 - arr) / 255.0, 0.0, 1.0)


def sample_isocontour(alpha: np.ndarray, level: float = 0.5, step_px: float = 0.5) -> np.ndarray:
    pts_all = []
    for c in find_contours(alpha, level=level):
        if len(c) < 2:
            continue
        diffs = np.diff(c, axis=0)
        lens = np.hypot(diffs[:, 0], diffs[:, 1])
        total = float(lens.sum())
        if total < 1e-6:
            continue
        cum = np.concatenate([[0.0], np.cumsum(lens)])
        n_samp = max(2, int(np.ceil(total / step_px)))
        s_grid = np.linspace(0.0, total, n_samp, endpoint=False)
        pts_all.append(np.column_stack([np.interp(s_grid, cum, c[:, 1]), np.interp(s_grid, cum, c[:, 0])]))
    return np.vstack(pts_all) if pts_all else np.empty((0, 2), dtype=np.float64)


def compare_alphas(ref_alpha: np.ndarray, cand_alpha: np.ndarray) -> dict:
    ref_b = ref_alpha >= 0.5
    cand_b = cand_alpha >= 0.5
    inter = int((ref_b & cand_b).sum())
    union = int((ref_b | cand_b).sum())
    xor = int((ref_b ^ cand_b).sum())
    ref_area = int(ref_b.sum())

    soft_inter = float(np.minimum(ref_alpha, cand_alpha).sum())
    soft_union = float(np.maximum(ref_alpha, cand_alpha).sum())

    p_ref = sample_isocontour(ref_alpha, 0.5)
    p_cand = sample_isocontour(cand_alpha, 0.5)
    if len(p_ref) > 0 and len(p_cand) > 0:
        d_rc, _ = cKDTree(p_cand).query(p_ref)
        d_cr, _ = cKDTree(p_ref).query(p_cand)
        both = np.concatenate([d_rc, d_cr])
        bd_mean = float(both.mean())
        bd_p95 = float(np.percentile(both, 95))
        bd_max = float(both.max())
    else:
        bd_mean = bd_p95 = bd_max = float("nan")

    return {
        "iou_05": inter / union if union > 0 else 0.0,
        "soft_iou": soft_inter / soft_union if soft_union > 0 else 0.0,
        "norm_xor_05": xor / ref_area if ref_area > 0 else float("nan"),
        "bd_mean_px": bd_mean,
        "bd_p95_px": bd_p95,
        "bd_max_px": bd_max,
        "excess_px": int((cand_b & ~ref_b).sum()),
        "missing_px": int((ref_b & ~cand_b).sum()),
        "ref_area_px": ref_area,
        "cand_area_px": int(cand_b.sum()),
    }


def make_error_map(ref_alpha: np.ndarray, cand_alpha: np.ndarray) -> np.ndarray:
    ref_b = ref_alpha >= 0.5
    cand_b = cand_alpha >= 0.5
    h, w = ref_alpha.shape
    rgb = np.full((h, w, 3), 246, dtype=np.uint8)
    rgb[ref_b & cand_b] = (42, 42, 46)
    rgb[cand_b & ~ref_b] = (225, 29, 72)   # excess ink (red)
    rgb[ref_b & ~cand_b] = (37, 99, 235)   # missing ink (blue)
    return rgb


def curvature_discipline(svg_text: str) -> dict:
    """Measure contour/segment counts, G1 join share, and median/p90 |Δκ| at smooth joins."""
    from svgpathtools import CubicBezier, Line, parse_path

    def cubic_k(seg: CubicBezier, t: float) -> float:
        d1 = seg.derivative(t)
        p0, p1, p2, p3 = seg.start, seg.control1, seg.control2, seg.end
        d2 = 6 * (1 - t) * (p2 - 2 * p1 + p0) + 6 * t * (p3 - 2 * p2 + p1)
        sp = abs(d1)
        if sp < 1e-6:
            return float("nan")
        return (d1.real * d2.imag - d1.imag * d2.real) / (sp**3)

    root = ET.fromstring(svg_text)
    contours = cubics = lines = g1 = corners = 0
    kjumps: list[float] = []
    for el in root.iter():
        if el.tag.split("}")[-1] != "path":
            continue
        d = el.attrib.get("d", "").strip()
        if not d:
            continue
        p = parse_path(d)
        for sub in p.continuous_subpaths():
            segs = [s for s in sub if abs(s.end - s.start) > 1e-5]
            if not segs:
                continue
            contours += 1
            for i, s in enumerate(segs):
                if isinstance(s, Line):
                    lines += 1
                elif isinstance(s, CubicBezier):
                    cubics += 1
                prev = segs[i - 1]
                t0 = prev.unit_tangent(1.0)
                t1 = s.unit_tangent(0.0)
                dot = max(-1.0, min(1.0, t0.real * t1.real + t0.imag * t1.imag))
                deg = math.degrees(math.acos(dot))
                if deg < 5.0:
                    g1 += 1
                    k0 = cubic_k(prev, 1.0) if isinstance(prev, CubicBezier) else 0.0
                    k1 = cubic_k(s, 0.0) if isinstance(s, CubicBezier) else 0.0
                    if math.isfinite(k0) and math.isfinite(k1):
                        kjumps.append(abs(k1 - k0))
                else:
                    corners += 1
    kj = np.array(kjumps) if kjumps else np.array([0.0])
    return {
        "contours": contours,
        "cubics": cubics,
        "lines": lines,
        "segments": cubics + lines,
        "g1_smooth_joins": g1,
        "corner_joins": corners,
        "dk_median": float(np.median(kj)),
        "dk_p90": float(np.percentile(kj, 90)),
    }
