#!/usr/bin/env python3
"""Generate and visually audit the systematic off-hand ornamental `dens` wordmark family.

Loads `offhand_ornamental_v1.style.json` from Deplume `018245ad`, composes a 6-member
single-continuous-trajectory family varying topology, slant, loop aspect, nib axis,
contrast, and sweep scale, verifies trajectory/width continuity and profile conformance,
and renders large-scale black-on-warm-white comparison sheets + separate diagnostics.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from deplume import load_style_profile
from deplume.render import svg_to_rgb
from deplume.schema import DeplumeDocument
from deplume.stroke import ExpandedStroke

from compose_offhand import (
    OffhandWordmarkParams,
    audit_wordmark_and_profile,
    build_offhand_document,
    render_nonzero_svg,
)

WARM_WHITE = "#fdfdfc"
WARM_PAPER = "#f3f3f2"
LINE_RULE = "#d4d4d0"
INK_BLACK = "#141414"
QUIET_GRAY = "#555554"

DEFAULT_PROFILE = Path("../deplume/corpus/profiles/offhand_ornamental_v1.style.json")


def build_family_specs() -> list[OffhandWordmarkParams]:
    """Six-member systematic parametric family spanning three off-hand topologies and
    controlled variation along slant, elliptical aspect, nib axis, contrast, and sweep scale.
    """
    return [
        # --- Topology A: Nested Whorl d + Off-Hand Plume Whip ---
        OffhandWordmarkParams(
            id="dens_oh_a1_whorl_under_blade",
            title="A1 · Whorl & Horizontal Under-Blade",
            subtitle="slant 32° · aspect 2.05 · nib −74° (horizontal blade) · contrast 5.2× · under-sweep whip",
            topology="whorl_whip",
            slant_deg=32.0,
            loop_aspect=2.05,
            nib_angle_deg=-74.0,
            contrast_target=5.2,
            hairline_px=2.5,
            max_shade_px=17.2,
            sweep_scale=1.00,
            letter_spacing=1.00,
            whip_mode="under_left",
        ),
        OffhandWordmarkParams(
            id="dens_oh_a2_whorl_dennis_whip",
            title="A2 · Oblique Whorl & Ascending Whip",
            subtitle="slant 38° · aspect 2.30 · nib −52° (oblique blade) · contrast 5.8× · Dennis ascending whip",
            topology="whorl_whip",
            slant_deg=38.0,
            loop_aspect=2.30,
            nib_angle_deg=-52.0,
            contrast_target=5.8,
            hairline_px=2.3,
            max_shade_px=17.5,
            sweep_scale=1.04,
            letter_spacing=1.04,
            whip_mode="diagonal_right",
            canvas_width=1120.0,
        ),
        # --- Topology B: Reverse-Entry Overhead S-Sweep -> Tilted d-e-n-s ---
        OffhandWordmarkParams(
            id="dens_oh_b1_canopy_horiz_blade",
            title="B1 · Overhead S-Arch (Horizontal Blade)",
            subtitle="slant 26° · aspect 1.82 · nib −74° (horizontal blade) · contrast 4.8× · compact arch",
            topology="canopy_sweep",
            slant_deg=26.0,
            loop_aspect=1.82,
            nib_angle_deg=-74.0,
            contrast_target=4.8,
            hairline_px=2.6,
            max_shade_px=16.8,
            sweep_scale=0.96,
            letter_spacing=0.98,
        ),
        OffhandWordmarkParams(
            id="dens_oh_b2_canopy_oblique_sweep",
            title="B2 · Overhead S-Arch (Oblique Sweep)",
            subtitle="slant 36° · aspect 2.25 · nib −50° (oblique blade) · contrast 5.6× · sweeping arch",
            topology="canopy_sweep",
            slant_deg=36.0,
            loop_aspect=2.25,
            nib_angle_deg=-50.0,
            contrast_target=5.6,
            hairline_px=2.4,
            max_shade_px=17.2,
            sweep_scale=1.08,
            letter_spacing=1.04,
        ),
        # --- Topology C: Forward Ductus -> Grand Framing Oval Return ---
        OffhandWordmarkParams(
            id="dens_oh_c1_framing_oval_horiz",
            title="C1 · Framing Oval (Horizontal Blade)",
            subtitle="slant 30° · aspect 2.05 · nib −74° (horizontal blade) · contrast 5.0× · balanced oval",
            topology="framing_oval",
            slant_deg=30.0,
            loop_aspect=2.05,
            nib_angle_deg=-74.0,
            contrast_target=5.0,
            hairline_px=2.5,
            max_shade_px=17.0,
            sweep_scale=1.00,
            letter_spacing=1.00,
        ),
        OffhandWordmarkParams(
            id="dens_oh_c2_framing_oval_dramatic",
            title="C2 · Framing Oval (High-Slant Oblique)",
            subtitle="slant 38° · aspect 2.30 · nib −48° (oblique blade) · contrast 6.0× · wide sweep",
            topology="framing_oval",
            slant_deg=38.0,
            loop_aspect=2.30,
            nib_angle_deg=-48.0,
            contrast_target=6.0,
            hairline_px=2.3,
            max_shade_px=17.8,
            sweep_scale=1.08,
            letter_spacing=1.05,
            canvas_width=1100.0,
        ),
    ]


def _load_font(size: int, serif: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if serif:
        paths = [
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ]
    else:
        paths = [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_large_scale_sheet(
    items: list[tuple[OffhandWordmarkParams, DeplumeDocument, str]],
    out_path: Path,
) -> None:
    """Spacious large-scale presentation sheet: clean black ink (#141414) on warm white (#fdfdfc)."""
    cols = 2
    rows = math.ceil(len(items) / cols)
    card_w, card_h = 1160, 560
    pad_x, pad_y = 64, 52
    gap_x, gap_y = 48, 56
    header_h = 124
    footer_h = 48
    W = 2 * pad_x + cols * card_w + (cols - 1) * gap_x
    H = header_h + pad_y + rows * card_h + (rows - 1) * gap_y + footer_h

    canvas = Image.new("RGB", (W, H), WARM_WHITE)
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(38, serif=True, bold=True)
    f_sub = _load_font(19, serif=False, bold=False)
    f_card = _load_font(23, serif=True, bold=True)
    f_meta = _load_font(15, serif=False, bold=False)
    f_foot = _load_font(14, serif=False, bold=False)

    draw.text((pad_x, 30), "dens — Off-Hand Ornamental Single-Trajectory Wordmark Family", fill=INK_BLACK, font=f_title)
    draw.text(
        (pad_x, 80),
        "Profile-constrained loops, sweeps & transitions composed directly into letterforms (offhand_ornamental_v1 · Deplume 018245ad).",
        fill=QUIET_GRAY,
        font=f_sub,
    )
    draw.line([(pad_x, header_h), (W - pad_x, header_h)], fill=LINE_RULE, width=2)

    for idx, (params, doc, svg_tight) in enumerate(items):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (card_w + gap_x)
        y0 = header_h + pad_y + r * (card_h + gap_y)

        # Clean warm-white gallery frame
        draw.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=WARM_WHITE, outline=LINE_RULE, width=1)

        # Render tight SVG cleanly centered at large scale inside the gallery frame
        # Parse viewBox aspect ratio from svg_tight
        vb_tok = svg_tight.split('viewBox="')[1].split('"')[0].split()
        vw, vh = float(vb_tok[2]), float(vb_tok[3])
        avail_w = card_w - 72
        avail_h = card_h - 118
        scale = min(avail_w / max(vw, 1.0), avail_h / max(vh, 1.0))
        rw = max(1, int(round(vw * scale)))
        rh = max(1, int(round(vh * scale)))
        rgb = svg_to_rgb(svg_tight, width=rw, height=rh, background=WARM_WHITE)
        im = Image.fromarray(rgb)
        px = x0 + (card_w - rw) // 2
        py = y0 + 24 + (avail_h - rh) // 2
        canvas.paste(im, (px, py))

        # Minimal restrained caption along bottom of card
        cap_y = y0 + card_h - 68
        draw.line([(x0 + 28, cap_y - 8), (x0 + card_w - 28, cap_y - 8)], fill=LINE_RULE, width=1)
        draw.text((x0 + 28, cap_y), params.title, fill=INK_BLACK, font=f_card)
        draw.text((x0 + 28, cap_y + 30), params.subtitle, fill=QUIET_GRAY, font=f_meta)

    draw.text(
        (pad_x, H - 32),
        "Black ink (#141414) on warm white (#fdfdfc) · Each alternative is one continuous open Deplume StrokeSpec (editable .deplume.json).",
        fill=QUIET_GRAY,
        font=f_foot,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def render_diagnostic_sheet(
    items: list[tuple[OffhandWordmarkParams, DeplumeDocument, ExpandedStroke, dict[str, Any]]],
    out_path: Path,
) -> None:
    """Separate diagnostic sheet: trajectory direction, C2 width & asymmetry, crossings,
    continuity checks, and Deplume `check_profile_constraints` conformance.
    """
    n = len(items)
    fig = plt.figure(figsize=(19, 4.1 * n + 1.2), dpi=140)
    fig.patch.set_facecolor(WARM_WHITE)
    gs = fig.add_gridspec(n, 3, width_ratios=[1.55, 1.05, 1.05], hspace=0.40, wspace=0.26)
    fig.suptitle(
        "Off-Hand Family Diagnostics — Single-Trajectory Continuity, Width Modulation & offhand_ornamental_v1 Conformance",
        fontsize=14,
        fontweight="bold",
        color=INK_BLACK,
        y=0.992,
    )
    cmap = plt.get_cmap("turbo")

    for row, (params, doc, exp, aud) in enumerate(items):
        ax0 = fig.add_subplot(gs[row, 0])
        ax0.set_facecolor(WARM_WHITE)
        out_pts = np.array([[s.point(t).real, s.point(t).imag] for s in exp.contours[0] for t in np.linspace(0, 1, 7)])
        ax0.fill(out_pts[:, 0], out_pts[:, 1], color="#cbd5e1", alpha=0.55, zorder=1)
        ax0.plot(out_pts[:, 0], out_pts[:, 1], color="#64748b", lw=0.45, alpha=0.7, zorder=2)

        xy = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])
        u = exp.arc_s / max(float(exp.arc_s[-1]), 1e-6)
        w_tot = exp.half_widths_l + exp.half_widths_r
        segs = np.stack([xy[:-1], xy[1:]], axis=1)
        lc = LineCollection(segs, cmap=cmap, array=u[:-1], linewidths=np.clip(w_tot[:-1] * 0.20, 0.7, 3.8), alpha=0.95, zorder=4)
        ax0.add_collection(lc)

        for ua in np.linspace(0.05, 0.94, 14):
            ia = int(np.argmin(np.abs(u - ua)))
            ib = min(len(xy) - 1, ia + 3)
            dx, dy = xy[ib, 0] - xy[ia, 0], xy[ib, 1] - xy[ia, 1]
            m = max(math.hypot(dx, dy), 1e-6)
            ax0.annotate(
                "",
                xy=(xy[ia, 0] + dx / m * 11.0, xy[ia, 1] + dy / m * 11.0),
                xytext=(xy[ia, 0], xy[ia, 1]),
                arrowprops=dict(arrowstyle="-|>", color="#111827", lw=1.0, mutation_scale=9),
                zorder=6,
            )
        ax0.scatter([xy[0, 0]], [xy[0, 1]], s=55, color="#16a34a", edgecolor="white", lw=1.1, zorder=8)
        ax0.scatter([xy[-1, 0]], [xy[-1, 1]], s=55, color="#dc2626", marker="s", edgecolor="white", lw=1.1, zorder=8)
        for cx in aud["crossings"]:
            ax0.scatter([cx["x"]], [cx["y"]], s=40, facecolors="none", edgecolors="#ea580c", lw=1.4, zorder=7)

        xmin, xmax = float(out_pts[:, 0].min()) - 28, float(out_pts[:, 0].max()) + 28
        ymin, ymax = float(out_pts[:, 1].min()) - 24, float(out_pts[:, 1].max()) + 24
        ax0.set_xlim(xmin, xmax)
        ax0.set_ylim(ymax, ymin)
        ax0.set_aspect("equal")
        ax0.set_title(
            f"{params.title} (L={aud['arc_length_px']:.0f}px, {aud['knot_count']} knots, {aud['crossing_count']} xings)",
            fontsize=9.2,
            fontweight="bold",
        )
        ax0.tick_params(labelsize=7)
        for sn in ("top", "right"):
            ax0.spines[sn].set_visible(False)

        ax1 = fig.add_subplot(gs[row, 1])
        ax1.set_facecolor(WARM_WHITE)
        ax1.fill_between(u, 0, w_tot, color="#ff671f", alpha=0.16)
        ax1.plot(u, w_tot, color=INK_BLACK, lw=1.5, label=f"w(u) [{aud['width_min_px']:.1f}-{aud['width_max_px']:.1f}px]")
        ax1.plot(u, exp.half_widths_l, color="#0284c7", lw=0.9, ls="--", label="wl")
        ax1.plot(u, exp.half_widths_r, color="#db2777", lw=0.9, ls=":", label="wr")
        ax1.set_xlim(0, 1)
        ax1.set_ylim(0, max(20.0, aud["width_max_px"] * 1.18))
        ax1.set_xlabel("Normalized arc length u = s / L", fontsize=8)
        ax1.set_ylabel("Width (px)", fontsize=8)
        ax1.set_title(
            f"C² Width (p90/p10={aud['width_contrast_p90_p10']:.2f}×, max ρ={aud['max_inner_rho']:.2f})",
            fontsize=9.0,
            fontweight="bold",
        )
        ax1.legend(loc="upper right", fontsize=7, frameon=True, facecolor=WARM_WHITE)
        ax1.tick_params(labelsize=7)
        for sn in ("top", "right"):
            ax1.spines[sn].set_visible(False)

        ax2 = fig.add_subplot(gs[row, 2])
        ax2.axis("off")
        p_checks = "\n".join(
            f"  [{c['status']:4s}] {c['name'][:26]:26s} {c['observed']:.3f}"
            for c in aud["profile_primitives_checks"]
        )
        txt = (
            f"PARAMS: slant={params.slant_deg:.0f}° aspect={params.loop_aspect:.2f} "
            f"nib={params.nib_angle_deg:.0f}° C*={params.contrast_target:.1f}×\n"
            f"CONTINUITY & OUTLINE ({'PASS' if aud['pass_continuity_and_outline'] else 'CHECK'}):\n"
            f"  max ΔP={aud['max_pos_jump_px']:.5f}px · max Δθ={aud['max_tangent_jump_deg']:.4f}° · med Δκ={aud['median_kappa_jump']:.5f}\n"
            f"  max |κ|·h={aud['max_inner_rho']:.3f} (clamped={aud['clamped_samples']}) · kinks={aud['boundary_kink_count']}\n"
            f"  crossings: n={aud['crossing_count']} (med={aud['median_crossing_angle_deg']:.0f}°, min={aud['min_crossing_angle_deg']:.0f}°)\n"
            f"PROFILE CONFORMANCE (offhand_ornamental_v1):\n"
            f"  whole stroke: score={aud['profile_whole_score']:.3f} ({'PASS' if aud['profile_whole_passed'] else 'WARN'})\n"
            f"  constituent primitives: score={aud['profile_primitives_score']:.3f} ({'PASS' if aud['profile_primitives_passed'] else 'WARN'})\n"
            f"{p_checks}"
        )
        ax2.text(
            0.01,
            0.97,
            txt,
            transform=ax2.transAxes,
            va="top",
            ha="left",
            fontsize=7.2,
            family="monospace",
            color=INK_BLACK,
            bbox=dict(boxstyle="round,pad=0.45", facecolor=WARM_PAPER, edgecolor=LINE_RULE),
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, facecolor=WARM_WHITE, bbox_inches="tight")
    plt.close(fig)


def render_magnification_audit(
    items: list[tuple[OffhandWordmarkParams, DeplumeDocument, ExpandedStroke, dict[str, Any]]],
    out_path: Path,
) -> None:
    """High-magnification expanded outline audit across critical joins for all six variants."""
    n = len(items)
    fig, axes = plt.subplots(n, 4, figsize=(16, 3.1 * n), dpi=140)
    fig.patch.set_facecolor(WARM_WHITE)
    fig.suptitle(
        "Off-Hand Family High-Magnification Outline Audit (Checking Discontinuities, Bowties & Pinches)",
        fontsize=13.5,
        fontweight="bold",
        color=INK_BLACK,
        y=0.995,
    )

    for row, (params, doc, exp, aud) in enumerate(items):
        st = doc.strokes[0]
        by_tag = {km["tag"]: st.knots[km["knot_index"]] for km in st.metadata.get("knot_primitives", []) if km.get("tag")}
        k_d = by_tag.get("canopy_to_d") or by_tag.get("d_entry") or st.knots[3]
        k_de = by_tag.get("d_to_e") or st.knots[len(st.knots) // 3]
        k_n = by_tag.get("n_rebound") or st.knots[len(st.knots) * 3 // 5]
        k_s = by_tag.get("s_inflection") or st.knots[-6]

        zones = [
            ("d bowl / ascender", k_d.x, k_d.y, 82.0),
            ("d → e eye & bridge", k_de.x, k_de.y, 76.0),
            ("n hairline rebound", k_n.x, k_n.y, 64.0),
            ("s cap, spine & exit", k_s.x, k_s.y, 84.0),
        ]
        contour = exp.contours[0]
        out_pts = np.array([[s.point(t).real, s.point(t).imag] for s in contour for t in np.linspace(0, 1, 11)])
        join_pts = np.array([[s.p0.real, s.p0.imag] for s in contour])
        sp_pts = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])

        short_id = params.title.split("·")[0].strip()
        for col, (ztitle, cx, cy, half) in enumerate(zones):
            ax = axes[row, col]
            ax.set_facecolor(WARM_WHITE)
            ax.fill(out_pts[:, 0], out_pts[:, 1], color=INK_BLACK, alpha=0.16, zorder=1)
            ax.plot(out_pts[:, 0], out_pts[:, 1], color=INK_BLACK, lw=1.25, zorder=3)
            ax.scatter(join_pts[:, 0], join_pts[:, 1], s=5, color="#0284c7", alpha=0.6, zorder=4)
            ax.plot(sp_pts[:, 0], sp_pts[:, 1], color="#e11d48", lw=0.85, ls="--", alpha=0.82, zorder=5)
            ax.set_xlim(cx - half, cx + half)
            ax.set_ylim(cy + half, cy - half)
            ax.set_aspect("equal")
            ax.set_title(f"{short_id}: {ztitle}", fontsize=8.8, fontweight="bold")
            ax.tick_params(labelsize=6.5)
            for sn in ("top", "right"):
                ax.spines[sn].set_visible(False)

    plt.tight_layout(rect=[0, 0, 1, 0.975])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, facecolor=WARM_WHITE)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate the off-hand ornamental dens wordmark family.")
    ap.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    ap.add_argument("--out-root", type=Path, default=Path("design/wordmark/offhand_family"))
    args = ap.parse_args()

    profile = load_style_profile(args.profile)
    out_root = args.out_root
    specs_dir = out_root / "specs"
    out_dir = out_root / "outputs"
    specs_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    family = build_family_specs()
    large_items = []
    diag_items = []
    audits: dict[str, Any] = {}

    for params in family:
        doc, _ = build_offhand_document(params, profile)
        doc.save(specs_dir / f"{params.id}.deplume.json")

        svg_warm, exp = render_nonzero_svg(doc, background=WARM_WHITE, ink_color=INK_BLACK, padding=24.0)
        svg_mark, _ = render_nonzero_svg(doc, background="none", ink_color=INK_BLACK, padding=14.0)
        (out_dir / f"{params.id}_warm.svg").write_text(svg_warm)
        (out_dir / f"{params.id}_mark.svg").write_text(svg_mark)

        aud = audit_wordmark_and_profile(doc, profile)
        audits[params.id] = aud
        print(
            f"[{params.id}] cont={aud['pass_continuity_and_outline']} "
            f"max_dTh={aud['max_tangent_jump_deg']}deg max_rho={aud['max_inner_rho']} "
            f"kinks={aud['boundary_kink_count']} xings={aud['crossing_count']} "
            f"(med={aud['median_crossing_angle_deg']}deg) "
            f"W=[{aud['width_min_px']},{aud['width_max_px']}] C={aud['width_contrast_p90_p10']}x "
            f"prof_prim={aud['profile_primitives_score']:.3f}({aud['profile_primitives_passed']}) "
            f"prof_whole={aud['profile_whole_score']:.3f}"
        )

        large_items.append((params, doc, svg_warm))
        diag_items.append((params, doc, exp, aud))

    (out_dir / "audit.json").write_text(json.dumps(audits, indent=2) + "\n")
    render_large_scale_sheet(large_items, out_dir / "family_large_scale.png")
    render_diagnostic_sheet(diag_items, out_dir / "family_diagnostics.png")
    render_magnification_audit(diag_items, out_dir / "family_magnification_audit.png")
    print(f"Wrote {out_dir / 'family_large_scale.png'}, {out_dir / 'family_diagnostics.png'}, and {out_dir / 'family_magnification_audit.png'}")


if __name__ == "__main__":
    main()
