#!/usr/bin/env python3
"""Generate the three single-trajectory `dens` wordmark candidates via Deplume.

Each candidate is ONE continuous open `StrokeSpec` (`closed=False`) inside an
editable `deplume.v1` `.deplume.json` document, re-stroked with historical
parameters recovered from *Vive la plume* (1605), *Alle goede gifte* (1605),
and the historic italic `et` ligature.

Produces:
  - Editable `.deplume.json` specs under `design/wordmark/specs/`
  - Clean standalone SVGs (warm-white ink, skate-egg orange/black, transparent mark)
    under `design/wordmark/outputs/`
  - Verification metrics JSON (`design/wordmark/outputs/verification.json`)
  - Clean art-directed presentation sheet (`design/wordmark/outputs/design_sheet.png`)
  - Separate diagnostic sheet (`design/wordmark/outputs/diagnostic_sheet.png`)
  - High-magnification outline audit sheet (`design/wordmark/outputs/magnification_audit.png`)
"""

from __future__ import annotations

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

from deplume.render import svg_to_rgb
from deplume.schema import DeplumeDocument, PenSpec, TerminalSpec
from deplume.stroke import ExpandedStroke

from restroke import (
    DuctusKnot,
    DuctusSpec,
    HistoricalTransferParams,
    render_clean_wordmark_svg,
    restroke_ductus,
    verify_single_stroke,
)


# Exact dens site palette from docs/site/assets/stylesheets/extra.css
WARM_WHITE = "#fdfdfc"
WARM_PAPER = "#f3f3f2"
LINE_RULE = "#d4d4d0"
INK_BLACK = "#141414"
SKATE_ORANGE = "#ff671f"
ACCENT_INK = "#b43805"
QUIET_GRAY = "#555554"


def load_recovered_priors(analysis_path: Path) -> dict[str, Any]:
    if not analysis_path.exists():
        raise FileNotFoundError(
            f"Missing {analysis_path}. Run design/wordmark/scripts/study_specimens.py first."
        )
    return json.loads(analysis_path.read_text())


def build_candidate_1_canopy_arch(priors: dict[str, Any]) -> DuctusSpec:
    """Candidate 1: Reverse-entry overarching S-wave canopy -> uncial-italic d -> e -> n -> s.

    Iteration 3 master polish:
      - `d` bowl return aligned directly along `d`'s shaded stem centerline (eliminating
        the hairline sliver while remaining 100% single open G2 trajectory).
      - Tighter, sleeker integrated G1 teardrop canopy finial.
      - Slightly more breathing room inside `s`'s upper italic cap turn (max_rho ~ 0.50).
      - Harmonized inter-letter spacing (`d - e - n - s`) and firmer stem-hugging `n`.
    """
    style = HistoricalTransferParams(
        name="Chancery-Italic Canopy Arch",
        source_strokes=[
            "historic_et_italic:s002",
            "historic_et_italic:s001",
            "vlp_drawing_top:s022",
            "agg_top_ribbon:s042",
        ],
        pen=PenSpec(
            id="chancery_canopy_nib",
            kind="broad_nib",
            vertical_width=17.4,
            contrast=0.25,
            nib_angle_deg=-28.0,
        ),
        base_scale=1.0,
        min_hairline_px=3.6,
        max_shade_px=19.8,
        asym_base=0.01,
        asym_kappa_gain=0.055,
        inner_radius_guard=0.56,
        start_terminal=TerminalSpec(kind="taper", tip_radius=0.55, taper_fraction=0.012),
        end_terminal=TerminalSpec(kind="taper", tip_radius=0.60, taper_fraction=0.028),
        width_profile_samples=176,
        description=(
            "Broad-nib angle -28° (historic_et_italic -25°, vlp_drawing_top -35°), "
            "S-wave canopy swell ratio ~4.0x (et:s002 C=3.08-3.65x, vlp_drw:s022 C=4.21x), "
            "integrated G1 teardrop canopy finial and tapered italic exit."
        ),
    )

    knots = [
        # --- Canopy entry curl & grand overarching S-wave (right to left) ---
        DuctusKnot(614, 110, "canopy_finial", pressure=0.52, width_mult=0.62),
        DuctusKnot(640, 126, "canopy_finial", pressure=0.56, width_mult=0.66),
        DuctusKnot(604, 156, "canopy_trough", pressure=0.86, width_mult=0.90),
        DuctusKnot(514, 134, "canopy_wave", pressure=1.12, width_mult=1.15, tag="canopy_inflection"),
        DuctusKnot(394, 94, "canopy_crest", pressure=1.18, width_mult=1.18, tag="canopy_crest"),
        DuctusKnot(282, 106, "canopy_shoulder", pressure=0.94, width_mult=0.94),
        # --- Transition into d's tall ascender stem ---
        DuctusKnot(222, 168, "d_ascender", pressure=0.94, width_mult=0.96, tag="canopy_to_d"),
        DuctusKnot(200, 246, "d_stem", pressure=1.08, width_mult=1.08),
        DuctusKnot(182, 326, "d_stem_foot", pressure=0.92, width_mult=0.90),
        # --- Closed unslashed d bowl returning cleanly along d's shaded stem centerline ---
        DuctusKnot(134, 344, "d_bowl_base", pressure=0.84, width_mult=0.82),
        DuctusKnot(88, 300, "d_bowl_left", pressure=1.14, width_mult=1.12),
        DuctusKnot(102, 238, "d_bowl_upper", pressure=0.82, width_mult=0.76),
        DuctusKnot(154, 212, "d_bowl_top", pressure=0.60, width_mult=0.56),
        DuctusKnot(198, 246, "d_bowl_rejoin", pressure=0.44, width_mult=0.40, tension_out=1.15),
        DuctusKnot(189, 316, "d_stem_return", pressure=0.44, width_mult=0.40, tension_in=1.15),
        # --- Silky G2 d -> e foot-to-diagonal crossbar ---
        DuctusKnot(216, 340, "d_foot_exit", pressure=0.52, width_mult=0.48, tag="d_to_e"),
        DuctusKnot(264, 298, "e_bar_mid", pressure=0.48, width_mult=0.44),
        DuctusKnot(318, 260, "e_bar_right", pressure=0.54, width_mult=0.52),
        DuctusKnot(320, 226, "e_eye_top_r", pressure=0.66, width_mult=0.66),
        DuctusKnot(278, 214, "e_crown", pressure=0.78, width_mult=0.80),
        DuctusKnot(242, 266, "e_belly_upper", pressure=1.08, width_mult=1.08),
        DuctusKnot(252, 322, "e_belly_lower", pressure=1.06, width_mult=1.04),
        DuctusKnot(304, 344, "e_base", pressure=0.82, width_mult=0.78),
        # --- e -> n link into grounded stem-hugging calligraphic n ---
        DuctusKnot(352, 304, "e_to_n", pressure=0.50, width_mult=0.46, tag="e_to_n"),
        DuctusKnot(384, 240, "n_entry_up", pressure=0.52, width_mult=0.48),
        DuctusKnot(400, 218, "n_leg1_top", pressure=0.78, width_mult=0.78, tension_out=1.25),
        DuctusKnot(386, 280, "n_leg1_down", pressure=1.10, width_mult=1.08),
        DuctusKnot(376, 331, "n_leg1_foot", pressure=0.52, width_mult=0.46, tension_in=1.25, tension_out=1.40),
        DuctusKnot(385, 337, "n_rebound", pressure=0.40, width_mult=0.36, tension_in=1.40, tension_out=1.35),
        DuctusKnot(394, 288, "n_rebound_rise", pressure=0.44, width_mult=0.40, tension_in=1.20),
        DuctusKnot(414, 242, "n_arch_branch", pressure=0.54, width_mult=0.52),
        DuctusKnot(456, 214, "n_arch_crown", pressure=0.84, width_mult=0.86),
        DuctusKnot(486, 244, "n_leg2_shoulder", pressure=1.06, width_mult=1.06),
        DuctusKnot(474, 306, "n_leg2_down", pressure=1.08, width_mult=1.06),
        DuctusKnot(494, 338, "n_leg2_foot", pressure=0.58, width_mult=0.54, tag="n_to_s"),
        # --- n -> s hairline gliding into open-upper-bay italic s ---
        DuctusKnot(538, 286, "s_link_mid", pressure=0.42, width_mult=0.38),
        DuctusKnot(568, 224, "s_cap_entry", pressure=0.48, width_mult=0.44, tension_out=1.15),
        DuctusKnot(604, 210, "s_cap_top", pressure=0.62, width_mult=0.60, tension_in=1.15, tension_out=1.25),
        DuctusKnot(615, 221, "s_cap_tip", pressure=0.46, width_mult=0.42, tension_in=1.30, tension_out=1.30),
        DuctusKnot(582, 224, "s_cap_return", pressure=0.54, width_mult=0.52, tension_in=1.15),
        DuctusKnot(556, 248, "s_upper_left", pressure=0.92, width_mult=0.94),
        DuctusKnot(588, 282, "s_spine_mid", pressure=1.16, width_mult=1.14, tag="s_inflection"),
        DuctusKnot(614, 316, "s_lower_belly", pressure=1.08, width_mult=1.06),
        DuctusKnot(572, 344, "s_base", pressure=0.84, width_mult=0.80),
        DuctusKnot(532, 326, "s_tail", pressure=0.56, width_mult=0.52),
    ]

    return DuctusSpec(
        id="dens_01_canopy_arch",
        title="I. Canopy Arch",
        subtitle="Reverse-entry overarching S-wave canopy flowing into uncial-italic d → e → n → s",
        canvas_width=750.0,
        canvas_height=420.0,
        knots=knots,
        style=style,
        auto_start_teardrop={
            "rx": 6.8,
            "ry": 5.8,
            "offset_along": 6.2,
            "offset_left": -1.2,
            "angle_offset_deg": -12.0,
            "neck_t": 0.45,
            "bulb_t": 0.45,
        },
    )


def build_candidate_2_velde_flourish(priors: dict[str, Any]) -> DuctusSpec:
    """Candidate 2: Forward pointed-flex ductus (d -> e -> n -> s) with s unfurling into a grand return canopy.

    Iteration 3 master polish:
      - Unified lower `d` stem (no white sliver between rising and descending passes below
        the bowl shoulder) while preserving the tall slanted *Vive la plume* ascender loop.
      - Unmistakable S-inflected pointed-flex `s` (crisp upper head inflection + bold
        lower-right belly) exiting into a wide, unpinched lower oval launch that rises
        cleanly into the grand Van de Velde overhead return canopy.
    """
    style = HistoricalTransferParams(
        name="Van de Velde Pointed-Flex Return Sweep",
        source_strokes=[
            "vlp_engraving_top:s007",
            "vlp_engraving_top:s009",
            "vlp_engraving_bottom:s009",
            "vlp_engraving_bottom:s007",
            "agg_top_ribbon:s047",
        ],
        pen=PenSpec(
            id="velde_pointed_flex",
            kind="pointed_flex",
            hairline_width=3.0,
            max_width=19.8,
            nib_angle_deg=-44.0,
            directional_strength=0.68,
            asymmetry=0.02,
        ),
        base_scale=1.0,
        min_hairline_px=3.0,
        max_shade_px=19.5,
        asym_base=0.015,
        asym_kappa_gain=0.08,
        inner_radius_guard=0.56,
        start_terminal=TerminalSpec(kind="taper", tip_radius=0.50, taper_fraction=0.020),
        end_terminal=TerminalSpec(kind="taper", tip_radius=0.45, taper_fraction=0.068),
        width_profile_samples=180,
        description=(
            "Pointed flex nib -44° (vlp_engraving_top -40° / bottom -50°, r=0.54), "
            "contrast ~5.2-6.2x (vlp_eng:s007 C=4.20x, s009 C=4.50x, agg:s047 C=6.61x), "
            "macro-oval proportions ~1.75:1 and tapered quill terminals."
        ),
    )

    knots = [
        # --- d bowl (counter-clockwise, tucked cleanly into d's right stem) ---
        DuctusKnot(198, 234, "d_entry", pressure=0.22, width_mult=0.72),
        DuctusKnot(150, 212, "d_bowl_top", pressure=0.38, width_mult=0.88),
        DuctusKnot(98, 268, "d_bowl_left", pressure=0.94, width_mult=1.18),
        DuctusKnot(114, 326, "d_bowl_low", pressure=0.86, width_mult=1.06),
        DuctusKnot(168, 338, "d_bowl_base", pressure=0.44, width_mult=0.80),
        # --- Rise cleanly along d's stem into tall slanted Van de Velde ascender loop ---
        DuctusKnot(191, 286, "d_stem_rise_lo", pressure=0.26, width_mult=0.72),
        DuctusKnot(206, 212, "d_stem_cross", pressure=0.24, width_mult=0.68),
        DuctusKnot(252, 126, "d_asc_rise_hi", pressure=0.24, width_mult=0.68),
        DuctusKnot(246, 86, "d_loop_apex", pressure=0.34, width_mult=0.76),
        DuctusKnot(210, 114, "d_loop_left", pressure=0.66, width_mult=0.96),
        # --- Bold shaded d downstroke straight through stem to baseline ---
        DuctusKnot(196, 218, "d_stem_upper", pressure=0.98, width_mult=1.16),
        DuctusKnot(185, 316, "d_stem_lower", pressure=0.92, width_mult=1.08),
        # --- Smooth G2 d -> e foot-to-crossbar sweep ---
        DuctusKnot(216, 342, "d_foot_turn", pressure=0.34, width_mult=0.70, tag="d_to_e"),
        DuctusKnot(266, 302, "e_bar_mid", pressure=0.22, width_mult=0.64),
        DuctusKnot(322, 260, "e_bar_right", pressure=0.24, width_mult=0.66),
        DuctusKnot(322, 224, "e_eye_top", pressure=0.36, width_mult=0.76),
        DuctusKnot(280, 212, "e_crown", pressure=0.54, width_mult=0.90),
        DuctusKnot(246, 266, "e_belly_mid", pressure=0.94, width_mult=1.16),
        DuctusKnot(258, 322, "e_belly_low", pressure=0.84, width_mult=1.04),
        DuctusKnot(308, 342, "e_base", pressure=0.38, width_mult=0.74),
        # --- e -> n graceful open rhythm with stem-hugging rebound ---
        DuctusKnot(356, 298, "e_to_n", pressure=0.20, width_mult=0.64, tag="e_to_n"),
        DuctusKnot(386, 236, "n_entry_up", pressure=0.24, width_mult=0.68),
        DuctusKnot(402, 216, "n_leg1_crown", pressure=0.50, width_mult=0.88, tension_out=1.25),
        DuctusKnot(388, 278, "n_leg1_down", pressure=0.96, width_mult=1.16),
        DuctusKnot(378, 331, "n_leg1_foot", pressure=0.32, width_mult=0.68, tension_in=1.25, tension_out=1.40),
        DuctusKnot(387, 337, "n_rebound", pressure=0.18, width_mult=0.60, tension_in=1.40, tension_out=1.35),
        DuctusKnot(396, 286, "n_rebound_rise", pressure=0.20, width_mult=0.64, tension_in=1.20),
        DuctusKnot(418, 240, "n_arch_branch", pressure=0.26, width_mult=0.68),
        DuctusKnot(458, 214, "n_arch_crown", pressure=0.54, width_mult=0.90),
        DuctusKnot(486, 244, "n_leg2_shoulder", pressure=0.88, width_mult=1.10),
        DuctusKnot(474, 306, "n_leg2_down", pressure=0.94, width_mult=1.14),
        DuctusKnot(494, 338, "n_leg2_foot", pressure=0.32, width_mult=0.70, tag="n_to_s"),
        # --- n -> unmistakable S-inflected pointed-flex s (crisp head + bold right belly) ---
        DuctusKnot(540, 288, "s_rise_mid", pressure=0.18, width_mult=0.62),
        DuctusKnot(568, 224, "s_cap_entry", pressure=0.24, width_mult=0.66, tension_out=1.15),
        DuctusKnot(602, 211, "s_cap_top", pressure=0.40, width_mult=0.78, tension_in=1.15, tension_out=1.25),
        DuctusKnot(612, 222, "s_cap_tip", pressure=0.24, width_mult=0.64, tension_in=1.30, tension_out=1.30),
        DuctusKnot(582, 224, "s_cap_return", pressure=0.34, width_mult=0.72, tension_in=1.15),
        DuctusKnot(562, 248, "s_upper_left", pressure=0.68, width_mult=0.98),
        DuctusKnot(590, 282, "s_spine_mid", pressure=0.96, width_mult=1.18, tag="s_inflection"),
        DuctusKnot(612, 316, "s_lower_belly", pressure=0.90, width_mult=1.10),
        DuctusKnot(566, 344, "s_base", pressure=0.46, width_mult=0.80),
        # --- Wide, unpinched Van de Velde lower-left loop launching the overhead return canopy ---
        DuctusKnot(526, 326, "s_left_curl", pressure=0.24, width_mult=0.66),
        DuctusKnot(536, 362, "canopy_launch_low", pressure=0.20, width_mult=0.62),
        DuctusKnot(624, 354, "canopy_launch_r", pressure=0.22, width_mult=0.64, tag="s_to_canopy"),
        DuctusKnot(676, 250, "canopy_rise_r", pressure=0.26, width_mult=0.68),
        DuctusKnot(630, 120, "canopy_shoulder_r", pressure=0.66, width_mult=0.96),
        DuctusKnot(454, 70, "canopy_crest", pressure=0.98, width_mult=1.22, tag="canopy_crest"),
        DuctusKnot(278, 102, "canopy_cross_d", pressure=0.56, width_mult=0.88),
        DuctusKnot(132, 152, "canopy_tail", pressure=0.18, width_mult=0.54),
    ]

    return DuctusSpec(
        id="dens_02_velde_flourish",
        title="II. Van de Velde Sweep",
        subtitle="Forward pointed-flex ductus (d → e → n → s) unfurling into a grand overhead return canopy",
        canvas_width=760.0,
        canvas_height=425.0,
        knots=knots,
        style=style,
    )


def build_candidate_3_ribbon_cradle(priors: dict[str, Any]) -> DuctusSpec:
    """Candidate 3: Diagonal counterbalanced crest & baseline cradle.

    Iteration 3 master polish:
      - Poised, lower-curvature horizontal *Alle goede gifte* crest brow over `d`
        (eliminating the round "?" hook feel and matching `agg_top_ribbon:s042` sweep).
      - `d` bowl return aligned onto `d`'s shaded stem centerline (zero hairline sliver).
      - Slightly opened `s_cap_tip` & `n_rebound` turns + tighter inner-radius guard (`0.56`),
        bringing `max_rho` well below `0.62` (`PASS=True`, zero pinches/bowties).
      - Extended graceful baseline cradle tapering to a fine quill hairline beneath `d-e`.
    """
    style = HistoricalTransferParams(
        name="Alle Goede Gifte Crest & Cradle",
        source_strokes=[
            "agg_bottom_weaves:s051",
            "agg_bottom_weaves:s031",
            "agg_top_ribbon:s042",
            "vlp_engraving_top:s007",
        ],
        pen=PenSpec(
            id="agg_hybrid_quill",
            kind="pointed_flex",
            hairline_width=3.8,
            max_width=17.8,
            nib_angle_deg=-36.0,
            directional_strength=0.58,
            asymmetry=0.01,
        ),
        base_scale=1.0,
        min_hairline_px=3.8,
        max_shade_px=18.2,
        asym_base=0.01,
        asym_kappa_gain=0.05,
        inner_radius_guard=0.56,
        start_terminal=TerminalSpec(kind="taper", tip_radius=0.55, taper_fraction=0.050),
        end_terminal=TerminalSpec(kind="taper", tip_radius=0.45, taper_fraction=0.075),
        width_profile_samples=180,
        description=(
            "Firm quill angle -36° (agg_top_ribbon -40°, vlp_drawing_top -35°), "
            "robust ~3.6-4.2x contrast (agg_bottom:s051 C=4.71x, agg_top:s042 C=3.71x), "
            "poised horizontal d-crest brow balanced diagonally by a sweeping baseline cradle."
        ),
    )

    knots = [
        # --- Poised low-curvature Alle goede gifte upper-left crest brow into d's stem ---
        DuctusKnot(102, 134, "crest_entry", pressure=0.18, width_mult=0.60),
        DuctusKnot(182, 114, "crest_mid", pressure=0.84, width_mult=1.08, tag="canopy_crest"),
        DuctusKnot(264, 108, "crest_right", pressure=0.72, width_mult=0.96),
        DuctusKnot(274, 134, "crest_turn", pressure=0.56, width_mult=0.82),
        DuctusKnot(220, 184, "d_ascender", pressure=0.88, width_mult=1.04, tag="canopy_to_d"),
        DuctusKnot(200, 248, "d_stem", pressure=0.98, width_mult=1.12),
        DuctusKnot(182, 326, "d_stem_foot", pressure=0.84, width_mult=0.96),
        # --- Closed unslashed d bowl returning along d's shaded stem centerline ---
        DuctusKnot(134, 344, "d_bowl_base", pressure=0.72, width_mult=0.88),
        DuctusKnot(88, 300, "d_bowl_left", pressure=0.98, width_mult=1.14),
        DuctusKnot(102, 238, "d_bowl_upper", pressure=0.66, width_mult=0.84),
        DuctusKnot(154, 212, "d_bowl_top", pressure=0.44, width_mult=0.72),
        DuctusKnot(198, 246, "d_bowl_rejoin", pressure=0.28, width_mult=0.60, tension_out=1.15),
        DuctusKnot(189, 316, "d_stem_return", pressure=0.28, width_mult=0.60, tension_in=1.15),
        # --- Smooth G2 d -> e foot-to-diagonal crossbar ---
        DuctusKnot(218, 340, "d_foot_exit", pressure=0.36, width_mult=0.66, tag="d_to_e"),
        DuctusKnot(266, 298, "e_bar_mid", pressure=0.24, width_mult=0.60),
        DuctusKnot(320, 260, "e_bar_right", pressure=0.30, width_mult=0.66),
        DuctusKnot(322, 224, "e_eye_top", pressure=0.46, width_mult=0.78),
        DuctusKnot(280, 212, "e_crown", pressure=0.64, width_mult=0.92),
        DuctusKnot(244, 266, "e_belly_mid", pressure=0.98, width_mult=1.14),
        DuctusKnot(254, 322, "e_belly_low", pressure=0.90, width_mult=1.06),
        DuctusKnot(306, 344, "e_base", pressure=0.48, width_mult=0.80),
        # --- e -> n broad, sturdy grounded two-arch n ---
        DuctusKnot(354, 302, "e_to_n", pressure=0.24, width_mult=0.62, tag="e_to_n"),
        DuctusKnot(384, 240, "n_entry_up", pressure=0.28, width_mult=0.66),
        DuctusKnot(400, 216, "n_leg1_crown", pressure=0.62, width_mult=0.90, tension_out=1.25),
        DuctusKnot(386, 278, "n_leg1_down", pressure=0.98, width_mult=1.14),
        DuctusKnot(376, 331, "n_leg1_foot", pressure=0.34, width_mult=0.64, tension_in=1.25, tension_out=1.35),
        DuctusKnot(386, 337, "n_rebound", pressure=0.20, width_mult=0.56, tension_in=1.35, tension_out=1.30),
        DuctusKnot(396, 288, "n_rebound_rise", pressure=0.24, width_mult=0.60, tension_in=1.18),
        DuctusKnot(416, 242, "n_arch_branch", pressure=0.32, width_mult=0.68),
        DuctusKnot(458, 214, "n_arch_crown", pressure=0.64, width_mult=0.92),
        DuctusKnot(488, 244, "n_leg2_shoulder", pressure=0.92, width_mult=1.10),
        DuctusKnot(476, 306, "n_leg2_down", pressure=0.98, width_mult=1.14),
        DuctusKnot(496, 338, "n_leg2_foot", pressure=0.38, width_mult=0.70, tag="n_to_s"),
        # --- n -> open-upper-bay italic s (relaxed cap turn for zero inner-radius crowding) ---
        DuctusKnot(540, 286, "s_link_mid", pressure=0.22, width_mult=0.58),
        DuctusKnot(570, 224, "s_cap_entry", pressure=0.28, width_mult=0.64, tension_out=1.12),
        DuctusKnot(606, 209, "s_cap_top", pressure=0.46, width_mult=0.76, tension_in=1.12, tension_out=1.20),
        DuctusKnot(618, 221, "s_cap_tip", pressure=0.26, width_mult=0.60, tension_in=1.22, tension_out=1.22),
        DuctusKnot(584, 225, "s_cap_return", pressure=0.38, width_mult=0.70, tension_in=1.12),
        DuctusKnot(558, 248, "s_upper_left", pressure=0.76, width_mult=0.98),
        DuctusKnot(590, 282, "s_spine_mid", pressure=1.00, width_mult=1.16, tag="s_inflection"),
        DuctusKnot(616, 316, "s_lower_belly", pressure=0.92, width_mult=1.08),
        DuctusKnot(568, 344, "s_base", pressure=0.56, width_mult=0.84),
        # --- Restrained sweeping baseline cradle balancing the upper-left d crest ---
        DuctusKnot(518, 350, "cradle_enter", pressure=0.42, width_mult=0.76, tag="s_to_cradle"),
        DuctusKnot(412, 384, "cradle_trough", pressure=0.88, width_mult=1.08),
        DuctusKnot(276, 386, "cradle_mid", pressure=0.50, width_mult=0.80),
        DuctusKnot(164, 362, "cradle_tail", pressure=0.16, width_mult=0.52),
    ]

    return DuctusSpec(
        id="dens_03_ribbon_cradle",
        title="III. Crest & Cradle",
        subtitle="Poised d-crest brow balanced diagonally by a restrained Alle goede gifte baseline cradle",
        canvas_width=750.0,
        canvas_height=430.0,
        knots=knots,
        style=style,
    )


def _load_ui_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _load_serif_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_design_sheet(
    items: list[tuple[DuctusSpec, DeplumeDocument, str, str, str]],
    out_path: Path,
) -> None:
    """Clean art-directed design presentation sheet (no diagnostic clutter)."""
    n = len(items)
    W = 2100
    row_h = 510
    header_h = 118
    footer_h = 46
    H = header_h + n * row_h + footer_h
    canvas = Image.new("RGB", (W, H), WARM_WHITE)
    draw = ImageDraw.Draw(canvas)

    f_title = _load_serif_font(34, bold=True)
    f_sub = _load_ui_font(17, bold=False)
    f_col = _load_ui_font(15, bold=True)
    f_label = _load_serif_font(23, bold=True)
    f_desc = _load_ui_font(14, bold=False)
    f_nav = _load_ui_font(14, bold=False)
    f_nav_bold = _load_ui_font(14, bold=True)
    f_small = _load_ui_font(12, bold=False)

    draw.text((64, 28), "dens — Single-Trajectory Calligraphic Wordmark Candidates", fill=INK_BLACK, font=f_title)
    draw.text(
        (64, 74),
        "Each candidate is one continuous open Deplume pen trajectory (letters and flourishes in a single stroke).",
        fill=QUIET_GRAY,
        font=f_sub,
    )
    draw.line([(64, header_h - 6), (W - 64, header_h - 6)], fill=LINE_RULE, width=2)

    c1_x, c1_w = 64, 650
    c2_x, c2_w = 744, 650
    c3_x, c3_w = 1424, 612

    col_y = header_h + 10
    draw.text((c1_x, col_y), "BLACK INK ON WARM WHITE (#fdfdfc)", fill=QUIET_GRAY, font=f_col)
    draw.text((c2_x, col_y), "SKATE-EGG ORANGE & BLACK (#ff671f)", fill=QUIET_GRAY, font=f_col)
    draw.text((c3_x, col_y), "REALISTIC SITE HEADER & SCALE CHECK", fill=QUIET_GRAY, font=f_col)

    nav_tabs = ["Home", "Get started", "Construction", "Cases", "Model", "Research", "Blog"]

    for idx, (ductus, doc, svg_warm, svg_orange, svg_trans) in enumerate(items):
        ry = header_h + 44 + idx * row_h
        draw.text((c1_x, ry), ductus.title, fill=INK_BLACK, font=f_label)
        draw.text((c1_x + 265, ry + 5), ductus.subtitle, fill=QUIET_GRAY, font=f_desc)

        panel_y = ry + 38
        panel_h = 370

        # Panel 1: Warm white card
        draw.rectangle([c1_x, panel_y, c1_x + c1_w, panel_y + panel_h], fill=WARM_WHITE, outline=LINE_RULE, width=1)
        rgb_w = svg_to_rgb(svg_warm, width=c1_w - 28, height=panel_h - 24, background=WARM_WHITE)
        im_w = Image.fromarray(rgb_w)
        canvas.paste(im_w, (c1_x + 14, panel_y + 12))

        # Panel 2: Bright skate-egg orange card
        draw.rectangle([c2_x, panel_y, c2_x + c2_w, panel_y + panel_h], fill=SKATE_ORANGE, outline=SKATE_ORANGE, width=1)
        rgb_o = svg_to_rgb(svg_orange, width=c2_w - 28, height=panel_h - 24, background=SKATE_ORANGE)
        im_o = Image.fromarray(rgb_o)
        canvas.paste(im_o, (c2_x + 14, panel_y + 12))

        # Panel 3: Realistic header sizes
        draw.rectangle([c3_x, panel_y, c3_x + c3_w, panel_y + panel_h], fill=WARM_PAPER, outline=LINE_RULE, width=1)

        arr_w = np.asarray(im_w)
        ink_mask = np.any(arr_w < 200, axis=2)
        ys_m, xs_m = np.where(ink_mask)
        if len(xs_m) > 0:
            tight_crop = im_w.crop((int(xs_m.min()), int(ys_m.min()), int(xs_m.max()) + 1, int(ys_m.max()) + 1))
        else:
            tight_crop = im_w
        asp = tight_crop.width / max(tight_crop.height, 1)

        # (a) Exact desktop dens navbar (28px logo height = 1.55rem)
        bar1_y = panel_y + 30
        bar1_h = 50
        draw.rectangle([c3_x + 18, bar1_y, c3_x + c3_w - 18, bar1_y + bar1_h], fill=WARM_WHITE, outline=LINE_RULE, width=1)
        h_desk = 28
        w_desk = max(1, int(round(h_desk * asp)))
        logo_desk = tight_crop.resize((w_desk, h_desk), Image.Resampling.LANCZOS)
        canvas.paste(logo_desk, (c3_x + 34, bar1_y + (bar1_h - h_desk) // 2))

        tx = c3_x + 34 + w_desk + 26
        for ti, tab in enumerate(nav_tabs):
            if tx > c3_x + c3_w - 64:
                break
            col = ACCENT_INK if ti == 0 else INK_BLACK
            fn = f_nav_bold if ti == 0 else f_nav
            draw.text((tx, bar1_y + 16), tab, fill=col, font=fn)
            bbox = draw.textbbox((tx, bar1_y + 16), tab, font=fn)
            if ti == 0:
                draw.line([(bbox[0], bar1_y + bar1_h - 2), (bbox[2], bar1_y + bar1_h - 2)], fill=ACCENT_INK, width=2)
            tx = bbox[2] + 18
        draw.text((c3_x + 20, bar1_y + bar1_h + 6), "Desktop navbar — 28 px logo height (1.55 rem CSS target)", fill=QUIET_GRAY, font=f_small)

        # (b) Compact mobile/drawer bar (22px tall)
        bar2_y = bar1_y + 90
        bar2_h = 44
        draw.rectangle([c3_x + 18, bar2_y, c3_x + c3_w - 18, bar2_y + bar2_h], fill=WARM_WHITE, outline=LINE_RULE, width=1)
        h_mob = 22
        w_mob = max(1, int(round(h_mob * asp)))
        logo_mob = tight_crop.resize((w_mob, h_mob), Image.Resampling.LANCZOS)
        canvas.paste(logo_mob, (c3_x + 34, bar2_y + (bar2_h - h_mob) // 2))
        draw.text((c3_x + 34 + w_mob + 24, bar2_y + 14), "Search   ·   Cases   ·   Blog", fill=QUIET_GRAY, font=f_nav)
        draw.text((c3_x + 20, bar2_y + bar2_h + 6), "Compact / mobile drawer — 22 px logo height", fill=QUIET_GRAY, font=f_small)

        # (c) Skate-egg orange hero strip (62px logo height)
        bar3_y = bar2_y + 84
        bar3_h = 104
        draw.rectangle([c3_x + 18, bar3_y, c3_x + c3_w - 18, bar3_y + bar3_h], fill=SKATE_ORANGE)
        arr_o = np.asarray(im_o)
        ink_mask_o = arr_o[:, :, 0] < 120
        ys_o, xs_o = np.where(ink_mask_o)
        if len(xs_o) > 0:
            tight_o = im_o.crop((int(xs_o.min()), int(ys_o.min()), int(xs_o.max()) + 1, int(ys_o.max()) + 1))
        else:
            tight_o = im_o
        h_hero = 62
        w_hero = max(1, int(round(h_hero * asp)))
        logo_hero = tight_o.resize((w_hero, h_hero), Image.Resampling.LANCZOS)
        canvas.paste(logo_hero, (c3_x + 38, bar3_y + (bar3_h - h_hero) // 2))
        draw.text((c3_x + 38 + w_hero + 28, bar3_y + 28), "Trace what a passage lets", fill=INK_BLACK, font=f_nav_bold)
        draw.text((c3_x + 38 + w_hero + 28, bar3_y + 48), "readers infer and check it", fill=INK_BLACK, font=f_nav)
        draw.text((c3_x + 38 + w_hero + 28, bar3_y + 66), "against the evidence.", fill=INK_BLACK, font=f_nav)
        draw.text((c3_x + 20, bar3_y + bar3_h + 6), "Hero / feature scale on skate-egg orange — 62 px height", fill=QUIET_GRAY, font=f_small)

        if idx < n - 1:
            sep_y = ry + row_h - 32
            draw.line([(64, sep_y), (W - 64, sep_y)], fill=LINE_RULE, width=1)

    draw.text(
        (64, H - 30),
        "Generated directly from editable Deplume (.deplume.json) single-stroke specs · Deplume commit e6c7b2d",
        fill=QUIET_GRAY,
        font=f_small,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def render_diagnostic_sheet(
    items: list[tuple[DuctusSpec, DeplumeDocument, ExpandedStroke, dict[str, Any]]],
    priors: dict[str, Any],
    out_path: Path,
) -> None:
    """Separate diagnostic sheet showing single trajectory direction, variable width,
    self-crossings, and documented historical stroke parameters used.
    """
    n = len(items)
    fig = plt.figure(figsize=(19, 4.8 * n + 2.5), dpi=150)
    fig.patch.set_facecolor(WARM_WHITE)
    gs = fig.add_gridspec(
        n + 1,
        3,
        height_ratios=[*([1.0] * n), 0.50],
        width_ratios=[1.50, 1.05, 1.00],
        hspace=0.38,
        wspace=0.28,
    )

    fig.suptitle(
        "dens Single-Trajectory Diagnostics — Direction, Variable Width, Crossings & Historical Parameters",
        fontsize=15,
        fontweight="bold",
        color=INK_BLACK,
        y=0.985,
    )

    cmap = plt.get_cmap("turbo")

    for row, (ductus, doc, exp, ver) in enumerate(items):
        ax0 = fig.add_subplot(gs[row, 0])
        ax0.set_facecolor(WARM_WHITE)

        pts_outline = np.array([[s.point(t).real, s.point(t).imag] for s in exp.contours[0] for t in np.linspace(0, 1, 9)])
        ax0.fill(pts_outline[:, 0], pts_outline[:, 1], color="#cbd5e1", alpha=0.55, zorder=1)
        ax0.plot(pts_outline[:, 0], pts_outline[:, 1], color="#64748b", linewidth=0.55, alpha=0.75, zorder=2)

        xy = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])
        u = exp.arc_s / max(float(exp.arc_s[-1]), 1e-6)
        w_tot = exp.half_widths_l + exp.half_widths_r
        segs = np.stack([xy[:-1], xy[1:]], axis=1)
        lc = LineCollection(
            segs,
            cmap=cmap,
            array=u[:-1],
            linewidths=np.clip(w_tot[:-1] * 0.22, 0.8, 4.2),
            alpha=0.95,
            zorder=4,
        )
        ax0.add_collection(lc)

        for u_arr in np.linspace(0.05, 0.94, 15):
            idx_a = int(np.argmin(np.abs(u - u_arr)))
            idx_b = min(len(xy) - 1, idx_a + 3)
            dx, dy = xy[idx_b, 0] - xy[idx_a, 0], xy[idx_b, 1] - xy[idx_a, 1]
            mag = max(math.hypot(dx, dy), 1e-6)
            ax0.annotate(
                "",
                xy=(xy[idx_a, 0] + dx / mag * 10.0, xy[idx_a, 1] + dy / mag * 10.0),
                xytext=(xy[idx_a, 0], xy[idx_a, 1]),
                arrowprops=dict(arrowstyle="-|>", color="#111827", lw=1.1, mutation_scale=10),
                zorder=6,
            )

        ax0.scatter([xy[0, 0]], [xy[0, 1]], s=65, color="#16a34a", edgecolor="white", linewidth=1.3, zorder=8)
        ax0.text(xy[0, 0] + 7, xy[0, 1] - 8, "START (u=0)", fontsize=7.5, fontweight="bold", color="#15803d", zorder=9)
        ax0.scatter([xy[-1, 0]], [xy[-1, 1]], s=65, color="#dc2626", marker="s", edgecolor="white", linewidth=1.2, zorder=8)
        ax0.text(xy[-1, 0] + 7, xy[-1, 1] + 10, "END (u=1)", fontsize=7.5, fontweight="bold", color="#b91c1c", zorder=9)

        for cx in ver["self_crossings"]:
            ax0.scatter([cx["x"]], [cx["y"]], s=48, facecolors="none", edgecolors="#ea580c", linewidth=1.6, zorder=7)

        ax0.set_xlim(40, doc.canvas.width - 30)
        ax0.set_ylim(doc.canvas.height - 10, 35)
        ax0.set_aspect("equal")
        ax0.set_title(
            f"{ductus.title} (L={ver['arc_length_px']:.0f}px, {ver['knot_count']} knots, {ver['self_crossing_count']} crossings)",
            fontsize=9.8,
            fontweight="bold",
            color=INK_BLACK,
        )
        ax0.tick_params(labelsize=7.5)
        for sp_name in ("top", "right"):
            ax0.spines[sp_name].set_visible(False)

        ax1 = fig.add_subplot(gs[row, 1])
        ax1.set_facecolor(WARM_WHITE)
        ax1.fill_between(u, 0, w_tot, color="#ff671f", alpha=0.18, label="Total width w(u)")
        ax1.plot(u, w_tot, color=INK_BLACK, lw=1.7, label=f"w(u) [{ver['width_min_px']:.1f}–{ver['width_max_px']:.1f}px]")
        ax1.plot(u, exp.half_widths_l, color="#0284c7", lw=1.0, ls="--", label="left half-width wl")
        ax1.plot(u, exp.half_widths_r, color="#db2777", lw=1.0, ls=":", label="right half-width wr")
        for tr in ver["tagged_transitions"]:
            ax1.axvline(tr["u"], color="#94a3b8", lw=0.8, ls="-.")
            ax1.text(tr["u"] + 0.008, ver["width_max_px"] * 0.94, tr["tag"], fontsize=6.5, rotation=90, va="top", color="#475569")
        ax1.set_xlim(0.0, 1.0)
        ax1.set_ylim(0.0, max(22.0, ver["width_max_px"] * 1.18))
        ax1.set_xlabel("Normalized arc length u = s / L", fontsize=8.5)
        ax1.set_ylabel("Stroke width (px)", fontsize=8.5)
        ax1.set_title(
            f"C² Width & Asymmetry (C={ver['width_contrast_p90_p10']:.2f}×, max ρ={ver['max_inner_curvature_offset_ratio']:.2f})",
            fontsize=9.5,
            fontweight="bold",
        )
        ax1.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor=WARM_WHITE)
        ax1.tick_params(labelsize=7.5)
        for sp_name in ("top", "right"):
            ax1.spines[sp_name].set_visible(False)

        ax2 = fig.add_subplot(gs[row, 2])
        ax2.axis("off")
        pen = ductus.style.pen
        pen_desc = (
            f"broad_nib ({pen.nib_angle_deg:.0f}°, v={pen.vertical_width}px, c={pen.contrast})"
            if pen.kind == "broad_nib"
            else f"pointed_flex ({pen.nib_angle_deg:.0f}°, hair={pen.hairline_width}px, max={pen.max_width}px, dir={pen.directional_strength})"
        )
        tr_lines = []
        for tr in ver["tagged_transitions"][:4]:
            tr_lines.append(
                f"  • {tr['tag']}: ΔP={tr['pos_jump_px']:.4f}px, Δθ={tr['tangent_jump_deg']:.3f}°, Δκ={tr['kappa_jump']:.5f}"
            )
        txt = (
            f"STYLE: {ductus.style.name}\n"
            f"Pen: {pen_desc}\n"
            f"Terminals: {doc.strokes[0].start_terminal.kind} → {doc.strokes[0].end_terminal.kind}\n"
            f"Historical strokes used:\n"
            + "\n".join(f"  - {s}" for s in ductus.style.source_strokes)
            + "\n\n"
            f"CONTINUITY & OUTLINE AUDIT:\n"
            f"  Single open StrokeSpec: {ver['single_open_stroke']} (corners={ver['interior_corner_count']})\n"
            f"  Max smooth ΔP: {ver['smooth_knot_max_pos_jump_px']:.5f} px\n"
            f"  Max smooth Δθ: {ver['smooth_knot_max_tangent_jump_deg']:.4f}°\n"
            f"  Median / max Δκ: {ver['smooth_knot_median_kappa_jump']:.5f} / {ver['smooth_knot_max_kappa_jump']:.5f}\n"
            f"  Max inner |κ|·h: {ver['max_inner_curvature_offset_ratio']:.3f} (clamped={ver['cusp_clamped_samples']})\n"
            f"  Unexpected boundary kinks: {ver['unexpected_boundary_kink_count']}\n"
            f"  Ink box: {ver['ink_width_px']:.0f}×{ver['ink_height_px']:.0f}px (aspect {ver['aspect_ratio']:.2f}:1)\n"
            f"Key transitions:\n" + "\n".join(tr_lines)
        )
        ax2.text(
            0.01,
            0.97,
            txt,
            transform=ax2.transAxes,
            va="top",
            ha="left",
            fontsize=7.6,
            family="monospace",
            color=INK_BLACK,
            bbox=dict(boxstyle="round,pad=0.5", facecolor=WARM_PAPER, edgecolor=LINE_RULE),
        )

    ax_bot = fig.add_subplot(gs[n, :])
    ax_bot.axis("off")
    dutch = priors["aggregate_construction_priors"]["dutch_1605_broad_flourish_hand"]
    italic = priors["aggregate_construction_priors"]["historic_italic_et_hand"]
    summary_txt = (
        "RECOVERED HISTORICAL SPECIMEN PARAMETERS (Deplume e6c7b2d hybrid & contour-first recovery):\n"
        f"• Dutch 1605 corpus (Vive la plume 200649474/200614227 + Alle goede gifte 200614254, n={dutch['count']} selected clean trajectories): "
        f"nib axis -35° to -60° (r=0.27–0.54) · median aspect {dutch['median_ellipse_aspect']:.2f}:1 · "
        f"norm |κ|L med={dutch['median_norm_kappa_median']:.2f}, p90={dutch['median_norm_kappa_p90']:.2f} · "
        f"width contrast p90/p10={dutch['median_width_contrast_p90_p10']:.2f}× (peak {dutch['median_width_contrast_peak']:.2f}×) · "
        f"opposed-boundary asym p90={dutch['median_asym_p90_abs']:.3f} · terminals: taper/round.\n"
        f"• Historic italic et (et_original_crop, n={italic['count']}): nib axis -25° · S-wave canopy et:s002 (1 inflection, aspect 2.34:1, C=3.08–3.65×, u_peak=0.52) "
        f"& bowl et:s001 (aspect 1.49:1, C=3.35×) · terminals: integrated teardrop/round."
    )
    ax_bot.text(
        0.01,
        0.92,
        summary_txt,
        transform=ax_bot.transAxes,
        va="top",
        ha="left",
        fontsize=8.3,
        color=INK_BLACK,
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#fff7ed", edgecolor="#fdba74"),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor=WARM_WHITE, bbox_inches="tight")
    plt.close(fig)


def render_magnification_audit(
    items: list[tuple[DuctusSpec, DeplumeDocument, ExpandedStroke, dict[str, Any]]],
    out_path: Path,
) -> None:
    """High-magnification expanded outline inspection at critical zones for every candidate."""
    n = len(items)
    fig, axes = plt.subplots(n, 4, figsize=(16, 3.8 * n), dpi=150)
    fig.patch.set_facecolor(WARM_WHITE)
    fig.suptitle(
        "High-Magnification Expanded Outline Audit (Checking Discontinuities, Bowties & Pinches)",
        fontsize=14,
        fontweight="bold",
        color=INK_BLACK,
        y=0.99,
    )

    for row, (ductus, doc, exp, ver) in enumerate(items):
        st = doc.strokes[0]
        knot_by_tag = {km["tag"]: st.knots[km["knot_index"]] for km in st.metadata.get("knot_phases", []) if km.get("tag")}
        knot_by_phase = {km["phase"]: st.knots[km["knot_index"]] for km in st.metadata.get("knot_phases", [])}

        k_de = knot_by_tag.get("d_to_e", st.knots[len(st.knots) // 3])
        k_can = knot_by_tag.get("canopy_to_d") or knot_by_tag.get("canopy_crest") or st.knots[4]
        k_n = knot_by_phase.get("n_rebound", st.knots[len(st.knots) * 2 // 3])
        k_s = knot_by_tag.get("s_inflection", st.knots[-4])

        zones = [
            ("d → e transition", k_de.x, k_de.y, 76.0),
            ("Canopy / crest transition", k_can.x, k_can.y, 82.0),
            ("n hairline rebound", k_n.x, k_n.y, 58.0),
            ("s cap, spine & exit", k_s.x, k_s.y, 78.0),
        ]

        contour = exp.contours[0]
        out_pts = np.array([[s.point(t).real, s.point(t).imag] for s in contour for t in np.linspace(0, 1, 13)])
        join_pts = np.array([[s.p0.real, s.p0.imag] for s in contour])
        sp_pts = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])

        for col, (ztitle, cx, cy, half) in enumerate(zones):
            ax = axes[row, col] if n > 1 else axes[col]
            ax.set_facecolor(WARM_WHITE)
            ax.fill(out_pts[:, 0], out_pts[:, 1], color=INK_BLACK, alpha=0.16, zorder=1)
            ax.plot(out_pts[:, 0], out_pts[:, 1], color=INK_BLACK, lw=1.35, zorder=3)
            ax.scatter(join_pts[:, 0], join_pts[:, 1], s=7, color="#0284c7", alpha=0.65, zorder=4)
            ax.plot(sp_pts[:, 0], sp_pts[:, 1], color="#e11d48", lw=0.95, ls="--", alpha=0.85, zorder=5)
            ax.set_xlim(cx - half, cx + half)
            ax.set_ylim(cy + half, cy - half)
            ax.set_aspect("equal")
            ax.set_title(f"{ductus.title.split('.')[0]}: {ztitle}", fontsize=9.2, fontweight="bold")
            ax.tick_params(labelsize=7.0)
            for sname in ("top", "right"):
                ax.spines[sname].set_visible(False)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor=WARM_WHITE)
    plt.close(fig)


def main() -> None:
    root = Path("design/wordmark")
    priors = load_recovered_priors(root / "analysis/recovered_parameters.json")
    specs_dir = root / "specs"
    out_dir = root / "outputs"
    specs_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates = [
        build_candidate_1_canopy_arch(priors),
        build_candidate_2_velde_flourish(priors),
        build_candidate_3_ribbon_cradle(priors),
    ]

    design_items = []
    diag_items = []
    verifications = {}

    for ductus in candidates:
        doc = restroke_ductus(ductus)
        spec_path = specs_dir / f"{ductus.id}.deplume.json"
        doc.save(spec_path)

        svg_warm, exp = render_clean_wordmark_svg(doc, background=WARM_WHITE, ink_color=INK_BLACK)
        svg_orange, _ = render_clean_wordmark_svg(doc, background=SKATE_ORANGE, ink_color=INK_BLACK)
        svg_mark, _ = render_clean_wordmark_svg(doc, background="none", ink_color=INK_BLACK, padding=14.0)

        (out_dir / f"{ductus.id}_warm.svg").write_text(svg_warm)
        (out_dir / f"{ductus.id}_orange.svg").write_text(svg_orange)
        (out_dir / f"{ductus.id}_mark.svg").write_text(svg_mark)

        ver = verify_single_stroke(doc)
        verifications[ductus.id] = ver

        print(
            f"[{ductus.id}] PASS={ver['pass_all_numeric_checks']} "
            f"L={ver['arc_length_px']}px knots={ver['knot_count']} "
            f"max_dTheta={ver['smooth_knot_max_tangent_jump_deg']}deg "
            f"max_rho={ver['max_inner_curvature_offset_ratio']} clamped={ver['cusp_clamped_samples']} "
            f"kinks={ver['unexpected_boundary_kink_count']} xings={ver['self_crossing_count']} "
            f"W=[{ver['width_min_px']:.1f},{ver['width_max_px']:.1f}] C={ver['width_contrast_p90_p10']:.2f}x "
            f"box={ver['ink_width_px']:.0f}x{ver['ink_height_px']:.0f} ({ver['aspect_ratio']:.2f}:1)"
        )
        if ver["unexpected_boundary_kinks"]:
            print("  kinks:", ver["unexpected_boundary_kinks"][:4])

        design_items.append((ductus, doc, svg_warm, svg_orange, svg_mark))
        diag_items.append((ductus, doc, exp, ver))

    (out_dir / "verification.json").write_text(json.dumps(verifications, indent=2) + "\n")
    render_design_sheet(design_items, out_dir / "design_sheet.png")
    render_diagnostic_sheet(diag_items, priors, out_dir / "diagnostic_sheet.png")
    render_magnification_audit(diag_items, out_dir / "magnification_audit.png")
    print("Generated Iteration 3 sheets.")


if __name__ == "__main__":
    main()
