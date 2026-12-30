#!/usr/bin/env python3
"""Study supplied historical calligraphy specimens using Deplume.

Runs Deplume's hybrid (opposed-boundary + subpixel intensity-ridge) and
contour-first recovery engines on clean regions of:
  1. Jan van de Velde / Simon Frisius, *Vive la plume* (1605 engraving, Rijksmuseum 200649474)
  2. Jan van de Velde, *Vive la plume* (1605 pen drawing, Rijksmuseum 200614227)
  3. Jan van de Velde, *Alle goede gifte* (1605 pen drawing, Rijksmuseum 200614254)
  4. Historic italic `et` ligature crop (from dens-ligature-gen reference)

Extracts and documents:
  - stroke trajectories, opposed boundaries, width functions, cusp/terminal types
  - repeating large-scale curves (`SeparatedMotifPrior`: same-stroke turns vs macro-arcs)
  - directional nib model (`estimate_nib_width_model`)
  - per-stroke normalized curvature, signed turning, loop/arc ellipse proportions,
    opposed-boundary asymmetry, taper, and width modulation for selected clean strokes.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from deplume.contour_first import ContourFirstConfig, recover_contour_first_from_image
from deplume.geometry import fit_ellipse_pca, wrap_pi
from deplume.hybrid import HybridConfig, recover_hybrid_from_image
from deplume.motif import estimate_separated_motif_prior
from deplume.ranking import estimate_nib_width_model
from deplume.render import render_opposed_contours_rgb
from deplume.schema import DeplumeDocument, StrokeSpec
from deplume.stroke import ExpandedStroke, expand_stroke


DEFAULT_DEPLUME_ROOT = Path("../deplume")
DEFAULT_ET_CROP = Path("et_original_crop.png")


def _crop_to_temp(
    src_path: Path,
    out_path: Path,
    box: tuple[int, int, int, int] | None = None,
    max_width: int = 1100,
    red_bg_to_white: bool = False,
) -> tuple[int, int]:
    im = Image.open(src_path).convert("RGB")
    if box is not None:
        im = im.crop(box)
    if red_bg_to_white:
        arr = np.asarray(im, dtype=np.uint8)
        # In the red-background italic `et` crop, ink is near-black and background is red (high R).
        gray = arr[:, :, 0]
        im = Image.fromarray(np.stack([gray, gray, gray], axis=-1), mode="RGB")
    if im.width > max_width:
        scale = max_width / im.width
        im = im.resize((max_width, max(1, int(round(im.height * scale)))), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    return im.size


def _fit_arc_circle(pts_xy: np.ndarray) -> tuple[float, float]:
    """Kasa circle fit returning (radius_px, normalized_rms)."""
    if len(pts_xy) < 6:
        return 1e5, 1.0
    mean = pts_xy.mean(axis=0)
    q = pts_xy - mean
    x, y = q[:, 0], q[:, 1]
    span = max(float(np.hypot(pts_xy[-1, 0] - pts_xy[0, 0], pts_xy[-1, 1] - pts_xy[0, 1])), 10.0)
    A = np.column_stack([x, y, np.ones_like(x)])
    b = x * x + y * y
    try:
        sol, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        cx, cy = 0.5 * sol[0], 0.5 * sol[1]
        r2 = sol[2] + cx * cx + cy * cy
        if r2 > 9.0:
            rad = math.sqrt(float(r2))
            dists = np.hypot(x - cx, y - cy) - rad
            rms = float(math.sqrt(float(np.mean(dists * dists))))
            return rad, rms / span
    except np.linalg.LinAlgError:
        pass
    return 1e5, 1.0


def analyze_stroke(st: StrokeSpec, exp: ExpandedStroke) -> dict[str, Any] | None:
    """Measure geometric, curvature, width, asymmetry, and terminal parameters of one recovered stroke."""
    if len(exp.spine_pts) < 12:
        return None
    s = exp.arc_s
    L = float(s[-1])
    if L < 35.0:
        return None

    pts_xy = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])
    u = s / max(L, 1e-6)

    # Tangents, signed turning, and curvature along arc length
    dxy = np.gradient(pts_xy, axis=0)
    ds = np.maximum(np.hypot(dxy[:, 0], dxy[:, 1]), 1e-5)
    ang = np.unwrap(np.arctan2(dxy[:, 1], dxy[:, 0]))
    kappa = np.gradient(ang) / ds
    # Light smoothing to suppress sampling jitter while keeping true curvature peaks
    if len(kappa) >= 7:
        kern = np.array([0.1, 0.2, 0.4, 0.2, 0.1], dtype=np.float64)
        kappa_s = np.convolve(kappa, kern, mode="same")
    else:
        kappa_s = kappa

    # Normalized curvature: dimensionless kappa * L
    kappa_norm = kappa_s * L
    signed_turn_rad = float(ang[-1] - ang[0])
    signed_turn_deg = math.degrees(signed_turn_rad)
    total_abs_turn_deg = float(math.degrees(np.sum(np.abs(np.diff(ang)))))

    # Count robust inflection points (curvature sign flips above small noise floor)
    k_thresh = 0.35 / max(L, 1.0)
    nz_signs = [int(np.sign(k)) for k in kappa_s if abs(k) > k_thresh]
    inflections = 0
    for a, b in zip(nz_signs, nz_signs[1:]):
        if a != b:
            inflections += 1

    # Width function, modulation, asymmetry, and taper
    wl = exp.half_widths_l
    wr = exp.half_widths_r
    w_tot = wl + wr
    w_min = float(np.percentile(w_tot, 10))
    w_med = float(np.percentile(w_tot, 50))
    w_p90 = float(np.percentile(w_tot, 90))
    w_max = float(np.max(w_tot))
    contrast_ratio = float(w_p90 / max(w_min, 0.35))
    peak_contrast = float(w_max / max(w_min, 0.35))
    peak_idx = int(np.argmax(w_tot))
    u_peak = float(u[peak_idx])
    peak_tangent_deg = float(math.degrees(wrap_pi(float(ang[peak_idx]))))

    # Opposed-boundary asymmetry (wl - wr) / (wl + wr)
    asym = (wl - wr) / np.maximum(w_tot, 0.4)
    mean_asym = float(np.mean(asym))
    p90_abs_asym = float(np.percentile(np.abs(asym), 90))
    # Correlation between asymmetry and curvature sign (broad-nib/outer-edge swell)
    asym_kappa_corr = 0.0
    if float(np.std(asym)) > 1e-4 and float(np.std(kappa_s)) > 1e-6:
        asym_kappa_corr = float(np.corrcoef(asym, kappa_s)[0, 1])

    # Taper metrics at entry (first 15%) and exit (last 15%)
    n15 = max(3, int(round(0.15 * len(w_tot))))
    start_tip_ratio = float(w_tot[0] / max(w_p90, 0.4))
    end_tip_ratio = float(w_tot[-1] / max(w_p90, 0.4))
    start_taper_slope = float((w_tot[n15 - 1] - w_tot[0]) / max(float(s[n15 - 1] - s[0]), 1.0))
    end_taper_slope = float((w_tot[-n15] - w_tot[-1]) / max(float(s[-1] - s[-n15]), 1.0))

    # Bounding box, chord ratio, and ellipse/arc proportions
    xmin, ymin = float(pts_xy[:, 0].min()), float(pts_xy[:, 1].min())
    xmax, ymax = float(pts_xy[:, 0].max()), float(pts_xy[:, 1].max())
    chord = float(np.hypot(pts_xy[-1, 0] - pts_xy[0, 0], pts_xy[-1, 1] - pts_xy[0, 1]))
    chord_to_arc = chord / max(L, 1e-6)
    ell = fit_ellipse_pca(pts_xy)
    arc_rad, arc_rms = _fit_arc_circle(pts_xy)
    aspect = float(ell["rx"] / max(ell["ry"], 1e-4))

    # Regime / opposed-boundary quality from Deplume metadata
    meta = st.metadata or {}
    opposed_frac = float(meta.get("opposed_boundary_fraction", 1.0 if "left_contour" in meta else 0.0))
    regime_switches = int(meta.get("regime_switch_count", 0))
    cusp_count = sum(1 for k in st.knots[1:-1] if k.point_type == "corner")

    # Classify geometric role
    if abs(signed_turn_deg) >= 200.0 or chord_to_arc < 0.35:
        role = "loop_or_oval"
    elif inflections >= 1 and abs(signed_turn_deg) < 130.0 and total_abs_turn_deg >= 75.0:
        role = "s_wave_sweep"
    elif abs(signed_turn_deg) >= 65.0 and inflections <= 1:
        role = "broad_arch_sweep"
    else:
        role = "stem_or_link"

    # Cleanliness score favoring long, smooth, opposed-boundary verified trajectories with real width modulation
    smooth_penalty = min(float(np.percentile(np.abs(kappa_norm), 95)) / 40.0, 2.0)
    clean_score = (
        math.log1p(L) * 1.4
        + 1.6 * opposed_frac
        + 0.7 * min(contrast_ratio, 5.0)
        - 0.35 * regime_switches
        - 0.5 * smooth_penalty
        - 0.3 * cusp_count
    )

    return {
        "stroke_id": st.id,
        "role": role,
        "clean_score": round(clean_score, 3),
        "arc_length_px": round(L, 2),
        "chord_to_arc": round(chord_to_arc, 3),
        "bbox_xyxy": [round(xmin, 1), round(ymin, 1), round(xmax, 1), round(ymax, 1)],
        "knot_count": len(st.knots),
        "cusp_count": cusp_count,
        "start_terminal": st.start_terminal.kind,
        "end_terminal": st.end_terminal.kind,
        "opposed_boundary_fraction": round(opposed_frac, 3),
        "regime_switches": regime_switches,
        "signed_turning_deg": round(signed_turn_deg, 2),
        "total_abs_turning_deg": round(total_abs_turn_deg, 2),
        "inflection_count": inflections,
        "norm_kappa_median": round(float(np.median(np.abs(kappa_norm))), 3),
        "norm_kappa_p90": round(float(np.percentile(np.abs(kappa_norm), 90)), 3),
        "norm_kappa_max": round(float(np.max(np.abs(kappa_norm))), 3),
        "ellipse_rx_px": round(ell["rx"], 2),
        "ellipse_ry_px": round(ell["ry"], 2),
        "ellipse_aspect": round(aspect, 3),
        "ellipse_tilt_deg": round(ell["angle_deg"], 2),
        "ellipse_residual": round(ell["residual"], 3),
        "arc_radius_px": round(min(arc_rad, 9999.0), 2),
        "arc_circle_rms_norm": round(arc_rms, 4),
        "w_min_p10_px": round(w_min, 3),
        "w_median_px": round(w_med, 3),
        "w_p90_px": round(w_p90, 3),
        "w_max_px": round(w_max, 3),
        "width_contrast_p90_p10": round(contrast_ratio, 3),
        "width_contrast_peak": round(peak_contrast, 3),
        "u_peak_swell": round(u_peak, 3),
        "peak_tangent_deg": round(peak_tangent_deg, 1),
        "asym_mean": round(mean_asym, 4),
        "asym_p90_abs": round(p90_abs_asym, 4),
        "asym_kappa_corr": round(asym_kappa_corr, 3),
        "start_tip_ratio": round(start_tip_ratio, 3),
        "end_tip_ratio": round(end_tip_ratio, 3),
        "start_taper_slope": round(start_taper_slope, 4),
        "end_taper_slope": round(end_taper_slope, 4),
        # Normalized width profile sampled at 9 points u in [0, 1] for direct transport study
        "norm_width_curve_9pt": [
            round(float(np.interp(ui, u, w_tot / max(w_max, 0.4))), 3) for ui in np.linspace(0.0, 1.0, 9)
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Study historical calligraphy specimens using Deplume.")
    parser.add_argument("--deplume-root", type=Path, default=DEFAULT_DEPLUME_ROOT)
    parser.add_argument("--et-crop", type=Path, default=DEFAULT_ET_CROP)
    parser.add_argument("--out-dir", type=Path, default=Path("design/wordmark/analysis"))
    args = parser.parse_args()

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "_crops"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    specimens = [
        {
            "key": "vlp_engraving_top",
            "title": "Vive la plume (1605 engraving, upper canopy & sweeps)",
            "source_uri": "https://id.rijksmuseum.nl/200649474",
            "path": args.deplume_root / "journal/assets/vlp_200649474_engraving_std.jpg",
            "crop": (180, 190, 1880, 740),
            "max_width": 1000,
            "method": "hybrid",
            "red_bg": False,
        },
        {
            "key": "vlp_engraving_bottom",
            "title": "Vive la plume (1605 engraving, lower nested ovals & figure-8s)",
            "source_uri": "https://id.rijksmuseum.nl/200649474",
            "path": args.deplume_root / "journal/assets/vlp_200649474_engraving_std.jpg",
            "crop": (160, 710, 1880, 1290),
            "max_width": 1000,
            "method": "hybrid",
            "red_bg": False,
        },
        {
            "key": "vlp_drawing_top",
            "title": "Vive la plume (1605 pen drawing, upper sweeping arch)",
            "source_uri": "https://id.rijksmuseum.nl/200614227",
            "path": args.deplume_root / "journal/assets/vlp_200614227_drawing_std.jpg",
            "crop": (140, 120, 1680, 650),
            "max_width": 950,
            "method": "hybrid",
            "red_bg": False,
        },
        {
            "key": "agg_top_ribbon",
            "title": "Alle goede gifte (1605 pen drawing, upper bold oval ribbon)",
            "source_uri": "https://id.rijksmuseum.nl/200614254",
            "path": args.deplume_root / "journal/assets/agg_200614254_alle_goede_gifte_std.jpg",
            "crop": (540, 15, 1585, 305),
            "max_width": 1045,
            "method": "hybrid",
            "red_bg": False,
        },
        {
            "key": "agg_bottom_weaves",
            "title": "Alle goede gifte (1605 pen drawing, lower nested loops & sweeps)",
            "source_uri": "https://id.rijksmuseum.nl/200614254",
            "path": args.deplume_root / "journal/assets/agg_200614254_alle_goede_gifte_std.jpg",
            "crop": (420, 680, 1565, 998),
            "max_width": 1045,
            "method": "hybrid",
            "red_bg": False,
        },
        {
            "key": "historic_et_italic",
            "title": "Historic italic et ligature (opposed-boundary broad/italic swell & canopy)",
            "source_uri": "dens-ligature-gen/ref/et_original_crop.png",
            "path": args.et_crop,
            "crop": None,
            "max_width": 740,
            "method": "contour_first",
            "red_bg": True,
        },
    ]

    results: dict[str, Any] = {
        "deplume_commit": "e6c7b2d1175871f46fc722e23036122ee1c69304",
        "specimens": {},
        "selected_exemplars": [],
        "aggregate_construction_priors": {},
    }

    fig, axes = plt.subplots(len(specimens), 2, figsize=(15, 3.2 * len(specimens)), dpi=140)
    fig.patch.set_facecolor("#faf8f4")

    all_selected: list[dict[str, Any]] = []

    for row_idx, sp in enumerate(specimens):
        crop_path = tmp_dir / f"{sp['key']}.png"
        w_px, h_px = _crop_to_temp(
            sp["path"],
            crop_path,
            box=sp["crop"],
            max_width=sp["max_width"],
            red_bg_to_white=sp["red_bg"],
        )

        if sp["method"] == "contour_first":
            cf_cfg = ContourFirstConfig(max_stroke_width_px=64.0, min_stroke_length_px=15.0)
            rec = recover_contour_first_from_image(crop_path, cfg=cf_cfg)
        else:
            h_cfg = HybridConfig(max_stroke_width_px=42.0, min_stroke_length_px=18.0)
            rec = recover_hybrid_from_image(crop_path, cfg=h_cfg)

        doc: DeplumeDocument = rec.document
        pens = doc.pen_map()
        motif_prior = estimate_separated_motif_prior(doc)
        nib_model = estimate_nib_width_model(doc)

        stroke_records: list[dict[str, Any]] = []
        expanded_by_id: dict[str, ExpandedStroke] = {}
        for st in doc.strokes:
            pen = pens.get(st.pen_id, pens["default"])
            exp = expand_stroke(st, pen, samples_per_seg=19)
            expanded_by_id[st.id] = exp
            rec_st = analyze_stroke(st, exp)
            if rec_st is not None:
                stroke_records.append(rec_st)

        # Select representative clean trajectories covering diverse geometric roles
        stroke_records.sort(key=lambda r: r["clean_score"], reverse=True)
        picked: list[dict[str, Any]] = []
        seen_roles: dict[str, int] = {}
        for r in stroke_records:
            if r["arc_length_px"] < 75.0:
                continue
            role = r["role"]
            if seen_roles.get(role, 0) >= 2 and len(picked) >= 4:
                continue
            seen_roles[role] = seen_roles.get(role, 0) + 1
            picked.append(r)
            if len(picked) >= 5:
                break

        for p in picked:
            entry = dict(p)
            entry["specimen_key"] = sp["key"]
            entry["specimen_title"] = sp["title"]
            all_selected.append(entry)

        # Terminal distribution across all substantial strokes
        term_counts: dict[str, int] = {}
        total_cusps = 0
        for r in stroke_records:
            for tk in (r["start_terminal"], r["end_terminal"]):
                term_counts[tk] = term_counts.get(tk, 0) + 1
            total_cusps += r["cusp_count"]

        results["specimens"][sp["key"]] = {
            "title": sp["title"],
            "source_uri": sp["source_uri"],
            "crop_box_xyxy": list(sp["crop"]) if sp["crop"] else None,
            "analyzed_size_px": [w_px, h_px],
            "recovery_method": sp["method"],
            "recovered_stroke_count": len(doc.strokes),
            "substantial_stroke_count": len(stroke_records),
            "crossing_count": len(doc.crossings),
            "terminal_counts": term_counts,
            "total_interior_cusps": total_cusps,
            "nib_width_model": {
                "nib_angle_deg": round(math.degrees(nib_model.nib_angle_rad), 2),
                "w_hair_px": round(nib_model.w_hair, 3),
                "w_swell_px": round(nib_model.w_swell, 3),
                "directional_correlation": nib_model.correlation,
                "sample_count": nib_model.sample_count,
            },
            "motif_prior": motif_prior.to_summary_dict(),
            "selected_strokes": picked,
        }

        # Plot source crop (left) and opposed-boundary + selected trajectories highlight (right)
        ax_l, ax_r = axes[row_idx, 0], axes[row_idx, 1]
        src_img = np.asarray(Image.open(crop_path))
        ax_l.imshow(src_img)
        ax_l.set_title(f"{sp['title']} ({w_px}×{h_px})", fontsize=9.5, fontweight="bold")
        ax_l.axis("off")

        opp_rgb = render_opposed_contours_rgb(doc, width=w_px, height=h_px, show_ambiguous_zones=False)
        ax_r.imshow(opp_rgb)
        highlight_colors = ["#dc2626", "#2563eb", "#059669", "#d97706", "#7c3aed"]
        for ci, p in enumerate(picked):
            exp = expanded_by_id[p["stroke_id"]]
            col = highlight_colors[ci % len(highlight_colors)]
            ax_r.plot(exp.spine_pts.real, exp.spine_pts.imag, color=col, linewidth=2.1, alpha=0.92)
            mid_i = len(exp.spine_pts) // 2
            ax_r.text(
                float(exp.spine_pts.real[mid_i]),
                float(exp.spine_pts.imag[mid_i]),
                f"{p['stroke_id']}",
                color="white",
                fontsize=7.5,
                fontweight="bold",
                bbox={"facecolor": col, "edgecolor": "none", "pad": 1.3, "alpha": 0.9},
            )
        ax_r.set_title(
            f"Deplume {sp['method']}: {len(doc.strokes)} strokes, nib={math.degrees(nib_model.nib_angle_rad):.0f}° "
            f"(r={nib_model.correlation:.2f}), highlighted top {len(picked)}",
            fontsize=9.0,
        )
        ax_r.axis("off")

        print(
            f"[{sp['key']}] strokes={len(doc.strokes)} substantial={len(stroke_records)} "
            f"nib={math.degrees(nib_model.nib_angle_rad):.1f}deg (r={nib_model.correlation:.2f}) "
            f"picked={[p['stroke_id'] for p in picked]}"
        )

    # Aggregate construction priors across the clean Dutch 1605 strokes (VLP + AGG) vs italic et
    dutch_sel = [s for s in all_selected if s["specimen_key"] != "historic_et_italic"]
    et_sel = [s for s in all_selected if s["specimen_key"] == "historic_et_italic"]

    def _summarize(group: list[dict[str, Any]]) -> dict[str, Any]:
        if not group:
            return {}
        return {
            "count": len(group),
            "median_arc_length_px": round(float(np.median([s["arc_length_px"] for s in group])), 1),
            "median_norm_kappa_median": round(float(np.median([s["norm_kappa_median"] for s in group])), 3),
            "median_norm_kappa_p90": round(float(np.median([s["norm_kappa_p90"] for s in group])), 3),
            "median_abs_turning_deg": round(float(np.median([abs(s["signed_turning_deg"]) for s in group])), 1),
            "median_ellipse_aspect": round(float(np.median([s["ellipse_aspect"] for s in group])), 3),
            "median_ellipse_tilt_deg": round(float(np.median([s["ellipse_tilt_deg"] for s in group])), 1),
            "median_width_contrast_p90_p10": round(float(np.median([s["width_contrast_p90_p10"] for s in group])), 3),
            "median_width_contrast_peak": round(float(np.median([s["width_contrast_peak"] for s in group])), 3),
            "median_asym_p90_abs": round(float(np.median([s["asym_p90_abs"] for s in group])), 4),
            "median_u_peak_swell": round(float(np.median([s["u_peak_swell"] for s in group])), 3),
            "median_start_tip_ratio": round(float(np.median([s["start_tip_ratio"] for s in group])), 3),
            "median_end_tip_ratio": round(float(np.median([s["end_tip_ratio"] for s in group])), 3),
            "source_stroke_ids": [f"{s['specimen_key']}:{s['stroke_id']}" for s in group],
        }

    results["selected_exemplars"] = all_selected
    results["aggregate_construction_priors"] = {
        "dutch_1605_broad_flourish_hand": _summarize(dutch_sel),
        "historic_italic_et_hand": _summarize(et_sel),
    }

    plt.tight_layout(pad=1.0)
    sheet_path = out_dir / "specimen_strokes_summary.png"
    fig.savefig(sheet_path, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)

    json_path = out_dir / "recovered_parameters.json"
    json_path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Saved {json_path} and {sheet_path}")


if __name__ == "__main__":
    main()
