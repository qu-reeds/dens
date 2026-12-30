#!/usr/bin/env python3
"""Construct three example four-letter ``dens`` ligature specs demonstrating the
parametric vocabulary:
  - CalligraphicPen(vertical ~34, contrast ~0.40, angle ~-28 deg)
  - Exact Hobby G2 smooth cubic spines + straight diagonal bars
  - C2 smooth asymmetric widths (wl, wr) + shared structural joins
  - Integrated G1 tangent-blended teardrop/ball terminals (zero union notches)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dens_ligature.geometry import CalligraphicPen, SpineKnot
from dens_ligature.model import LigatureSpec, render_debug_svg, render_svg
from dens_ligature.stroke import StrokeSpec, TerminalSpec

PROTOTYPE_ROOT = Path(__file__).resolve().parent.parent


def build_dens_01_chancery_ribbon() -> LigatureSpec:
    """Design 1: Classic Chancery Italic Ribbon (`d` -> `e` -> `n` -> `s`)."""
    pen = CalligraphicPen(vertical=34.0, contrast=0.40, angle_deg=-28.0)

    joins = {
        "J1": (236.0, 232.0),
        "J2": (196.0, 386.0),
        "J3": (404.0, 272.0),
        "J4": (512.0, 232.0),
        "J5": (676.0, 396.0),
    }

    st_d_stem = StrokeSpec(
        name="d_stem",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=276.0, cy=88.0, rx=18.5, ry=23.5, angle_deg=17.0,
            neck_t_l=0.44, neck_t_r=0.44, bulb_t_l=0.44, bulb_t_r=0.44,
        ),
        end_cap=TerminalSpec(kind="round"),
        knots=[
            SpineKnot(268.0, 122.0, wl=0.66, wr=0.66),
            SpineKnot(236.0, 232.0, wl=0.94, wr=0.94, join="J1"),
            SpineKnot(212.0, 326.0, wl=0.96, wr=0.94),
            SpineKnot(196.0, 386.0, wl=0.88, wr=0.82, join="J2"),
        ],
    )

    st_d_bowl = StrokeSpec(
        name="d_bowl",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(236.0, 232.0, wl=0.56, wr=0.56, join="J1"),
            SpineKnot(182.0, 214.0, wl=0.66, wr=0.62),
            SpineKnot(116.0, 250.0, wl=0.94, wr=0.82),
            SpineKnot(86.0, 324.0, wl=1.12, wr=0.92),
            SpineKnot(106.0, 392.0, wl=1.06, wr=0.88),
            SpineKnot(156.0, 412.0, wl=0.86, wr=0.74),
            SpineKnot(196.0, 386.0, wl=0.62, wr=0.62, join="J2"),
        ],
    )

    st_e_bar = StrokeSpec(
        name="d_to_e_diag_bar",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(196.0, 386.0, wl=0.54, wr=0.54, point_type="line", join="J2"),
            SpineKnot(404.0, 272.0, wl=0.54, wr=0.54, join="J3"),
        ],
    )

    st_e_bowl = StrokeSpec(
        name="e_bowl_n_entry",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=394.0, cy=260.0, rx=15.5, ry=22.0, angle_deg=-22.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(382.0, 232.0, wl=0.54, wr=0.56),
            SpineKnot(338.0, 214.0, wl=0.66, wr=0.62),
            SpineKnot(280.0, 256.0, wl=0.94, wr=0.82),
            SpineKnot(262.0, 334.0, wl=1.12, wr=0.92),
            SpineKnot(294.0, 396.0, wl=1.04, wr=0.86),
            SpineKnot(360.0, 412.0, wl=0.84, wr=0.74),
            SpineKnot(428.0, 378.0, wl=0.62, wr=0.60),
            SpineKnot(478.0, 306.0, wl=0.56, wr=0.56),
            SpineKnot(512.0, 232.0, wl=0.56, wr=0.56, join="J4"),
        ],
    )

    st_n_left = StrokeSpec(
        name="n_left_leg",
        start_cap=TerminalSpec(kind="round"),
        end_cap=TerminalSpec(kind="round"),
        knots=[
            SpineKnot(512.0, 232.0, wl=0.74, wr=0.80, join="J4"),
            SpineKnot(488.0, 320.0, wl=0.96, wr=0.96),
            SpineKnot(462.0, 410.0, wl=0.90, wr=0.92),
        ],
    )

    st_n_arch = StrokeSpec(
        name="n_arch_s_tie",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(500.0, 268.0, wl=0.54, wr=0.54),
            SpineKnot(550.0, 220.0, wl=0.74, wr=0.72),
            SpineKnot(604.0, 220.0, wl=0.86, wr=0.82),
            SpineKnot(626.0, 266.0, wl=0.96, wr=0.94),
            SpineKnot(604.0, 344.0, wl=0.96, wr=0.94),
            SpineKnot(596.0, 398.0, wl=0.84, wr=0.80),
            SpineKnot(630.0, 412.0, wl=0.54, wr=0.54),
            SpineKnot(676.0, 396.0, wl=0.52, wr=0.52, join="J5"),
        ],
    )

    st_s = StrokeSpec(
        name="s_spine",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=784.0, cy=242.0, rx=16.5, ry=17.0, angle_deg=14.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(
            kind="teardrop",
            cx=686.0, cy=384.0, rx=17.5, ry=16.5, angle_deg=-20.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        knots=[
            SpineKnot(798.0, 224.0, wl=0.52, wr=0.52),
            SpineKnot(764.0, 212.0, wl=0.68, wr=0.66),
            SpineKnot(722.0, 240.0, wl=0.86, wr=0.80),
            SpineKnot(744.0, 294.0, wl=1.04, wr=1.02),
            SpineKnot(786.0, 340.0, wl=1.04, wr=1.02),
            SpineKnot(780.0, 388.0, wl=0.86, wr=0.80),
            SpineKnot(734.0, 412.0, wl=0.70, wr=0.68),
            SpineKnot(704.0, 404.0, wl=0.54, wr=0.54),
        ],
    )

    return LigatureSpec(
        name="dens_01_chancery_ribbon",
        description="Classic Chancery italic ribbon ligature: restrained 16-deg slant, even x-height, straight d-to-e diagonal eye bar, and hairline ligature entries into n and s.",
        width=880,
        height=490,
        pen=pen,
        joins=joins,
        strokes=[st_d_stem, st_d_bowl, st_e_bar, st_e_bowl, st_n_left, st_n_arch, st_s],
        metadata={"family": "dens_ligature_proposal_1", "style": "Classic Chancery Italic Ribbon"},
    )


def build_dens_02_et_diagonal_weave() -> LigatureSpec:
    """Design 2: Granjon `et`-Echo Diagonal & Swash (`d` + `e` + `n` + `s`)."""
    pen = CalligraphicPen(vertical=35.0, contrast=0.38, angle_deg=-29.0)

    joins = {
        "J1": (212.0, 240.0),
        "J2": (158.0, 388.0),
        "J3": (356.0, 268.0),
        "J4": (472.0, 232.0),
        "J5": (626.0, 396.0),
    }

    st_d_ascender = StrokeSpec(
        name="d_granjon_ascender",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=336.0, cy=78.0, rx=28.0, ry=35.5, angle_deg=22.0,
            neck_t_l=0.45, neck_t_r=0.45, bulb_t_l=0.45, bulb_t_r=0.45,
        ),
        end_cap=TerminalSpec(kind="round"),
        knots=[
            SpineKnot(310.0, 120.0, wl=0.58, wr=0.60),
            SpineKnot(256.0, 184.0, wl=0.76, wr=0.80),
            SpineKnot(212.0, 240.0, wl=0.92, wr=0.94, join="J1"),
            SpineKnot(178.0, 330.0, wl=0.96, wr=0.94),
            SpineKnot(158.0, 388.0, wl=0.88, wr=0.82, join="J2"),
        ],
    )

    st_d_bowl = StrokeSpec(
        name="d_bowl",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(212.0, 240.0, wl=0.56, wr=0.56, join="J1"),
            SpineKnot(156.0, 218.0, wl=0.68, wr=0.64),
            SpineKnot(90.0, 256.0, wl=0.98, wr=0.84),
            SpineKnot(62.0, 328.0, wl=1.18, wr=0.96),
            SpineKnot(82.0, 394.0, wl=1.12, wr=0.92),
            SpineKnot(126.0, 412.0, wl=0.88, wr=0.76),
            SpineKnot(158.0, 388.0, wl=0.62, wr=0.62, join="J2"),
        ],
    )

    st_e_diag = StrokeSpec(
        name="et_angle_e_bar",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(158.0, 388.0, wl=0.52, wr=0.52, point_type="line", join="J2"),
            SpineKnot(356.0, 268.0, wl=0.52, wr=0.52, join="J3"),
        ],
    )

    st_e_cradle = StrokeSpec(
        name="e_cradle_n_entry",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=348.0, cy=258.0, rx=16.5, ry=23.5, angle_deg=-24.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(334.0, 228.0, wl=0.54, wr=0.56),
            SpineKnot(288.0, 218.0, wl=0.66, wr=0.62),
            SpineKnot(234.0, 262.0, wl=0.98, wr=0.84),
            SpineKnot(216.0, 344.0, wl=1.20, wr=0.96),
            SpineKnot(260.0, 414.0, wl=1.18, wr=0.94),
            SpineKnot(342.0, 434.0, wl=0.96, wr=0.82),
            SpineKnot(412.0, 394.0, wl=0.66, wr=0.62),
            SpineKnot(450.0, 314.0, wl=0.56, wr=0.56),
            SpineKnot(472.0, 232.0, wl=0.56, wr=0.56, join="J4"),
        ],
    )

    st_n_left = StrokeSpec(
        name="n_left_leg",
        start_cap=TerminalSpec(kind="round"),
        end_cap=TerminalSpec(kind="round"),
        knots=[
            SpineKnot(472.0, 232.0, wl=0.76, wr=0.82, join="J4"),
            SpineKnot(448.0, 322.0, wl=0.96, wr=0.96),
            SpineKnot(424.0, 414.0, wl=0.90, wr=0.92),
        ],
    )

    st_n_arch = StrokeSpec(
        name="n_arch_s_bridge",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(460.0, 272.0, wl=0.54, wr=0.54),
            SpineKnot(508.0, 224.0, wl=0.76, wr=0.74),
            SpineKnot(560.0, 224.0, wl=0.88, wr=0.84),
            SpineKnot(582.0, 272.0, wl=0.98, wr=0.96),
            SpineKnot(562.0, 348.0, wl=0.98, wr=0.96),
            SpineKnot(554.0, 400.0, wl=0.86, wr=0.82),
            SpineKnot(588.0, 414.0, wl=0.54, wr=0.54),
            SpineKnot(626.0, 396.0, wl=0.52, wr=0.52, join="J5"),
        ],
    )

    st_s_flourish = StrokeSpec(
        name="s_swash_flourish",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=792.0, cy=194.0, rx=17.0, ry=17.5, angle_deg=14.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(
            kind="teardrop",
            cx=636.0, cy=384.0, rx=18.5, ry=17.5, angle_deg=-22.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        knots=[
            SpineKnot(816.0, 180.0, wl=0.52, wr=0.54),
            SpineKnot(826.0, 212.0, wl=0.58, wr=0.58),
            SpineKnot(782.0, 232.0, wl=0.72, wr=0.70),
            SpineKnot(726.0, 210.0, wl=0.84, wr=0.78),
            SpineKnot(680.0, 238.0, wl=0.92, wr=0.86),
            SpineKnot(704.0, 294.0, wl=1.10, wr=1.06),
            SpineKnot(746.0, 344.0, wl=1.08, wr=1.04),
            SpineKnot(738.0, 392.0, wl=0.86, wr=0.80),
            SpineKnot(686.0, 416.0, wl=0.72, wr=0.68),
            SpineKnot(654.0, 404.0, wl=0.54, wr=0.54),
        ],
    )

    return LigatureSpec(
        name="dens_02_et_diagonal_weave",
        description="Granjon et-echo diagonal ligature: soaring 32-deg oval finial on d, straight 45-deg diagonal e-bar, deep sweeping e-to-n undercradle, and spiral swash crowning italic s.",
        width=880,
        height=500,
        pen=pen,
        joins=joins,
        strokes=[st_d_ascender, st_d_bowl, st_e_diag, st_e_cradle, st_n_left, st_n_arch, st_s_flourish],
        metadata={"family": "dens_ligature_proposal_2", "style": "Granjon et-Echo Diagonal & Swash"},
    )


def build_dens_03_canopy_emblem() -> LigatureSpec:
    """Design 3: Uncial-Italic Canopied Compact Emblem (`d` + `e` + `n` + `s`)."""
    pen = CalligraphicPen(vertical=34.0, contrast=0.40, angle_deg=-28.0)

    joins = {
        "J1": (198.0, 242.0),
        "J2": (166.0, 386.0),
        "J3": (340.0, 282.0),
        "J4": (438.0, 246.0),
        "J5": (578.0, 396.0),
    }

    st_d_canopy = StrokeSpec(
        name="d_stem_swash_canopy",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(
            kind="teardrop",
            cx=614.0, cy=132.0, rx=18.0, ry=18.0, angle_deg=15.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        knots=[
            SpineKnot(166.0, 386.0, wl=0.86, wr=0.82, join="J2"),
            SpineKnot(184.0, 316.0, wl=0.96, wr=0.94),
            SpineKnot(198.0, 242.0, wl=0.92, wr=0.90, join="J1"),
            SpineKnot(222.0, 168.0, wl=0.72, wr=0.70),
            SpineKnot(292.0, 110.0, wl=0.86, wr=0.82),
            SpineKnot(396.0, 112.0, wl=1.18, wr=1.10),
            SpineKnot(504.0, 154.0, wl=1.20, wr=1.12),
            SpineKnot(596.0, 180.0, wl=0.94, wr=0.88),
            SpineKnot(656.0, 152.0, wl=0.58, wr=0.56),
            SpineKnot(654.0, 108.0, wl=0.50, wr=0.52),
            SpineKnot(626.0, 102.0, wl=0.50, wr=0.52),
        ],
    )

    st_d_bowl = StrokeSpec(
        name="d_bowl",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(198.0, 242.0, wl=0.56, wr=0.56, join="J1"),
            SpineKnot(148.0, 224.0, wl=0.68, wr=0.64),
            SpineKnot(88.0, 262.0, wl=0.96, wr=0.84),
            SpineKnot(64.0, 332.0, wl=1.16, wr=0.94),
            SpineKnot(84.0, 394.0, wl=1.08, wr=0.90),
            SpineKnot(132.0, 412.0, wl=0.86, wr=0.76),
            SpineKnot(166.0, 386.0, wl=0.62, wr=0.62, join="J2"),
        ],
    )

    st_e_bar = StrokeSpec(
        name="e_diagonal_bar",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(166.0, 386.0, wl=0.52, wr=0.52, point_type="line", join="J2"),
            SpineKnot(340.0, 282.0, wl=0.52, wr=0.52, join="J3"),
        ],
    )

    st_e_bowl = StrokeSpec(
        name="e_bowl_n_entry",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=332.0, cy=272.0, rx=15.0, ry=21.5, angle_deg=-22.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(322.0, 244.0, wl=0.54, wr=0.56),
            SpineKnot(280.0, 232.0, wl=0.66, wr=0.62),
            SpineKnot(230.0, 274.0, wl=0.96, wr=0.84),
            SpineKnot(216.0, 344.0, wl=1.14, wr=0.94),
            SpineKnot(248.0, 402.0, wl=1.06, wr=0.88),
            SpineKnot(314.0, 416.0, wl=0.86, wr=0.76),
            SpineKnot(378.0, 384.0, wl=0.62, wr=0.60),
            SpineKnot(416.0, 316.0, wl=0.56, wr=0.56),
            SpineKnot(438.0, 246.0, wl=0.56, wr=0.56, join="J4"),
        ],
    )

    st_n_left = StrokeSpec(
        name="n_left_leg",
        start_cap=TerminalSpec(kind="round"),
        end_cap=TerminalSpec(kind="round"),
        knots=[
            SpineKnot(438.0, 246.0, wl=0.74, wr=0.80, join="J4"),
            SpineKnot(416.0, 326.0, wl=0.96, wr=0.96),
            SpineKnot(394.0, 410.0, wl=0.90, wr=0.92),
        ],
    )

    st_n_arch = StrokeSpec(
        name="n_arch_s_tie",
        start_cap=TerminalSpec(kind="flat"),
        end_cap=TerminalSpec(kind="flat"),
        knots=[
            SpineKnot(426.0, 282.0, wl=0.54, wr=0.54),
            SpineKnot(470.0, 238.0, wl=0.74, wr=0.72),
            SpineKnot(518.0, 238.0, wl=0.86, wr=0.82),
            SpineKnot(540.0, 282.0, wl=0.96, wr=0.94),
            SpineKnot(522.0, 352.0, wl=0.96, wr=0.94),
            SpineKnot(516.0, 398.0, wl=0.84, wr=0.80),
            SpineKnot(546.0, 412.0, wl=0.54, wr=0.54),
            SpineKnot(578.0, 396.0, wl=0.52, wr=0.52, join="J5"),
        ],
    )

    st_s = StrokeSpec(
        name="s_compact",
        start_cap=TerminalSpec(
            kind="teardrop",
            cx=674.0, cy=258.0, rx=16.0, ry=16.5, angle_deg=14.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        end_cap=TerminalSpec(
            kind="teardrop",
            cx=588.0, cy=386.0, rx=17.0, ry=16.0, angle_deg=-20.0,
            neck_t_l=0.42, neck_t_r=0.42, bulb_t_l=0.42, bulb_t_r=0.42,
        ),
        knots=[
            SpineKnot(686.0, 240.0, wl=0.52, wr=0.52),
            SpineKnot(654.0, 230.0, wl=0.68, wr=0.66),
            SpineKnot(616.0, 258.0, wl=0.86, wr=0.80),
            SpineKnot(638.0, 306.0, wl=1.04, wr=1.02),
            SpineKnot(676.0, 348.0, wl=1.04, wr=1.00),
            SpineKnot(672.0, 392.0, wl=0.84, wr=0.80),
            SpineKnot(630.0, 414.0, wl=0.70, wr=0.66),
            SpineKnot(604.0, 404.0, wl=0.54, wr=0.54),
        ],
    )

    return LigatureSpec(
        name="dens_03_canopy_emblem",
        description="Uncial-italic canopied compact emblem: d's ascender unfurls into an overarching S-wave canopy above an interlocked d-e-n-s ligature.",
        width=750,
        height=490,
        pen=pen,
        joins=joins,
        strokes=[st_d_canopy, st_d_bowl, st_e_bar, st_e_bowl, st_n_left, st_n_arch, st_s],
        metadata={"family": "dens_ligature_proposal_3", "style": "Uncial-Italic Canopied Emblem"},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build example procedural ligature specs and SVGs.")
    parser.add_argument(
        "--out-specs",
        type=Path,
        default=PROTOTYPE_ROOT / "examples",
        help="Directory to write JSON specs (default: prototype/examples).",
    )
    parser.add_argument(
        "--out-svgs",
        type=Path,
        default=None,
        help="Optional directory to also render SVG and spine-debug SVG outputs.",
    )
    parser.add_argument("--fit-tol", type=float, default=0.10)
    args = parser.parse_args()

    args.out_specs.mkdir(parents=True, exist_ok=True)
    if args.out_svgs is not None:
        args.out_svgs.mkdir(parents=True, exist_ok=True)

    for fn in (build_dens_01_chancery_ribbon, build_dens_02_et_diagonal_weave, build_dens_03_canopy_emblem):
        spec = fn()
        spec.save(args.out_specs / f"{spec.name}.json")
        if args.out_svgs is not None:
            (args.out_svgs / f"{spec.name}.svg").write_text(render_svg(spec, fit_tol=args.fit_tol))
            (args.out_svgs / f"{spec.name}_spines.svg").write_text(render_debug_svg(spec, fit_tol=args.fit_tol))
        print(f"Built {spec.name}: {len(spec.strokes)} strokes, {sum(len(s.knots) for s in spec.strokes)} knots")


if __name__ == "__main__":
    main()
