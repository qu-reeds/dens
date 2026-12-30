#!/usr/bin/env python3
"""Profile-constrained single-trajectory off-hand ornamental composer for `dens`.

Built directly on Deplume commit `018245ad` and `corpus/profiles/offhand_ornamental_v1.style.json`.
Each letterform (`d`, `e`, `n`, `s`) is composed parametrically from profile-governed
primitives (tilted elliptical arcs/loops/whorls and low-curvature off-hand sweeps)
welded into ONE continuous open Hobby G2 `StrokeSpec` (`closed=False`, 0 corners)
with continuous C2 asymmetric width governed by `profile.nib_dynamics`.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Literal, Sequence

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString

from deplume import (
    CanvasSpec,
    DeplumeDocument,
    KnotSpec,
    StrokeSpec,
    TerminalSpec,
    WidthSample,
    build_profile_pen,
    check_profile_constraints,
)
from deplume.geometry import solve_hobby_spline, wrap_pi
from deplume.stroke import ExpandedStroke, cubics_to_svg_d, expand_stroke
from deplume.style_profile import StyleProfile


TopologyKind = Literal["whorl_whip", "canopy_sweep", "framing_oval"]
WhipKind = Literal["under_left", "diagonal_right"]


@dataclass
class OffhandWordmarkParams:
    """Meaningful construction parameters systematically varied across the wordmark family."""

    id: str
    title: str
    subtitle: str
    topology: TopologyKind
    slant_deg: float = 32.0          # Forward off-hand slant from vertical (deg)
    loop_aspect: float = 2.05        # Elliptical aspect rx/ry (profile median=2.07, q10=1.70, q90=2.93)
    nib_angle_deg: float = -74.0     # Nib axis within profile q10..q90 [-111.8, -32.2] (median=-82.0)
    contrast_target: float = 5.0     # Target peak/hairline ratio (profile q90=4.50, sweeps up to 6.5x)
    hairline_px: float = 2.5         # Base hairline thickness on 1040x500 canvas
    max_shade_px: float = 17.2       # Upper bound on primary blade swell
    sweep_scale: float = 1.0         # Amplitude/span multiplier on sweeping arches & framing loops
    letter_spacing: float = 1.0      # Horizontal cadence multiplier
    whip_mode: WhipKind = "under_left"
    x_height: float = 114.0
    baseline_y: float = 336.0
    canvas_width: float = 1040.0
    canvas_height: float = 500.0
    inner_radius_guard: float = 0.54


@dataclass
class ComposedNode:
    """A single waypoint emitted by a profile-constrained primitive."""

    x: float
    y: float
    primitive_id: str
    role: str
    emphasis: float = 1.0
    tension_in: float = 1.0
    tension_out: float = 1.0
    tag: str = ""


def _elliptical_arc(
    center: tuple[float, float],
    rx: float,
    aspect: float,
    tilt_deg: float,
    phi_start_deg: float,
    phi_end_deg: float,
    n_pts: int,
    *,
    primitive_id: str,
    role: str,
    emphasis: float = 1.0,
    scale_end: float = 1.0,
    drift_xy: tuple[float, float] = (0.0, 0.0),
    tag_first: str = "",
    tag_mid: str = "",
    tag_last: str = "",
) -> list[ComposedNode]:
    """Sample a profile-constrained tilted elliptical arc or nested spiral segment."""
    ry = rx / max(aspect, 1.05)
    th = math.radians(tilt_deg)
    ct, st = math.cos(th), math.sin(th)
    cx0, cy0 = center
    ts = np.linspace(0.0, 1.0, max(2, n_pts))
    phis = np.radians(np.linspace(phi_start_deg, phi_end_deg, max(2, n_pts)))

    nodes: list[ComposedNode] = []
    for idx, (t, phi) in enumerate(zip(ts, phis)):
        sc = 1.0 + (scale_end - 1.0) * float(t)
        u = rx * sc * math.cos(float(phi))
        v = ry * sc * math.sin(float(phi))
        cx = cx0 + drift_xy[0] * float(t)
        cy = cy0 + drift_xy[1] * float(t)
        x = cx + u * ct - v * st
        y = cy + u * st + v * ct
        tag = ""
        if idx == 0 and tag_first:
            tag = tag_first
        elif idx == len(ts) // 2 and tag_mid:
            tag = tag_mid
        elif idx == len(ts) - 1 and tag_last:
            tag = tag_last
        nodes.append(
            ComposedNode(
                x=float(x),
                y=float(y),
                primitive_id=primitive_id,
                role=role,
                emphasis=emphasis,
                tag=tag,
            )
        )
    return nodes


def _sweep_arc(
    p0: tuple[float, float],
    p1: tuple[float, float],
    arch_ratio: float,
    n_pts: int,
    *,
    primitive_id: str,
    role: str,
    emphasis: float = 1.0,
    s_wave: bool = False,
    s_asym: float = 0.0,
    tag_mid: str = "",
    tag_end: str = "",
) -> list[ComposedNode]:
    """Generate a low-curvature off-hand C-arch or S-wave sweep governed by `arch_over_length`."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    span = max(math.hypot(dx, dy), 1e-6)
    nx, ny = -dy / span, dx / span
    arch = span * arch_ratio
    ts = np.linspace(0.0, 1.0, max(3, n_pts))
    nodes: list[ComposedNode] = []
    for idx, t in enumerate(ts):
        tf = float(t)
        if s_wave:
            off = arch * (math.sin(2.0 * math.pi * tf) + s_asym * math.sin(math.pi * tf))
        else:
            off = arch * math.sin(math.pi * tf)
        x = x0 + dx * tf + nx * off
        y = y0 + dy * tf + ny * off
        tag = ""
        if idx == len(ts) // 2 and tag_mid:
            tag = tag_mid
        elif idx == len(ts) - 1 and tag_end:
            tag = tag_end
        nodes.append(
            ComposedNode(
                x=float(x),
                y=float(y),
                primitive_id=primitive_id,
                role=role,
                emphasis=emphasis,
                tag=tag,
            )
        )
    return nodes


def _dedup_join(chains: Sequence[list[ComposedNode]], min_dist: float = 6.5) -> list[ComposedNode]:
    """Concatenate primitive node chains cleanly, removing duplicate junction points."""
    out: list[ComposedNode] = []
    for ch in chains:
        for nd in ch:
            if out and math.hypot(nd.x - out[-1].x, nd.y - out[-1].y) < min_dist:
                if nd.tag and not out[-1].tag:
                    out[-1].tag = nd.tag
                continue
            out.append(nd)
    return out


def _slant_dx(dy: float, slant_deg: float) -> float:
    """Horizontal shift in Y-down for forward off-hand slant: up (`dy<0`) shifts right (`dx>0`)."""
    return -dy * math.tan(math.radians(slant_deg))


def _compose_e_n_s_core(
    params: OffhandWordmarkParams,
    profile: StyleProfile,
    *,
    e_x0: float,
    d_foot: tuple[float, float],
) -> tuple[list[list[ComposedNode]], dict[str, tuple[float, float]]]:
    """Compose `d->e` bridge, open tilted elliptical `e`, paired slanted elliptical-arch `n`,
    and proud S-inflected off-hand `s`.
    """
    xh = params.x_height
    by = params.baseline_y
    top_y = by - xh
    sl = params.slant_deg
    asp = float(np.clip(params.loop_aspect, 1.55, 2.75))
    sp = params.letter_spacing
    axis_tilt = -(90.0 - sl)

    # --- 1. e: Open tilted off-hand elliptical loop (`phi: +34° -> -248°` for airy mid-eye crossbar) ---
    e_rx = xh * 0.58 * (asp / 2.0) ** 0.20
    e_cx = e_x0 + 0.14 * xh
    e_cy = by - 0.50 * xh
    e_aspect = float(np.clip(asp * 0.86, 1.55, 2.15))

    e_loop = _elliptical_arc(
        center=(e_cx, e_cy),
        rx=e_rx,
        aspect=e_aspect,
        tilt_deg=axis_tilt,
        phi_start_deg=34.0,
        phi_end_deg=-248.0,
        n_pts=8,
        primitive_id="letter_e_loop",
        role="loop",
        emphasis=1.08,
        tag_last="e_exit",
    )
    e_bridge = _sweep_arc(
        d_foot,
        (e_loop[0].x, e_loop[0].y),
        arch_ratio=0.05,
        n_pts=3,
        primitive_id="bridge_d_to_e",
        role="transition",
        emphasis=0.52,
        tag_mid="d_to_e",
    )

    # --- 2. n: Two matched tilted elliptical arches with crisp stem-hugging hairline rebound ---
    n_gap = (0.78 + 0.12 * (asp - 2.0)) * xh * sp
    n1_foot_x = e_cx + n_gap
    n_pitch = (0.82 + 0.10 * (asp - 2.0)) * xh * sp
    n2_foot_x = n1_foot_x + n_pitch

    n1_top = (n1_foot_x + _slant_dx(-0.96 * xh, sl), top_y + 0.04 * xh)
    e_to_n = _sweep_arc(
        (e_loop[-1].x, e_loop[-1].y),
        (n1_top[0] - 0.18 * xh, top_y + 0.16 * xh),
        arch_ratio=0.05,
        n_pts=3,
        primitive_id="bridge_e_to_n",
        role="transition",
        emphasis=0.50,
        tag_mid="e_to_n",
    )
    n1_crown = ComposedNode(n1_top[0], n1_top[1], "letter_n_arch1", "loop", emphasis=0.92, tension_out=1.18)
    n1_mid = ComposedNode(n1_foot_x + _slant_dx(-0.48 * xh, sl), by - 0.48 * xh, "letter_n_arch1", "sweep", emphasis=1.14)
    n1_foot = ComposedNode(n1_foot_x, by - 0.02 * xh, "letter_n_arch1", "sweep", emphasis=0.48, tension_in=1.20, tension_out=1.32)

    # Tight, airy hairline rebound rising cleanly on the right flank of leg 1
    reb_pt = ComposedNode(
        x=n1_foot_x + 9.8,
        y=by + 4.8,
        primitive_id="letter_n_rebound",
        role="transition",
        emphasis=0.42,
        tension_in=1.32,
        tension_out=1.25,
        tag="n_rebound",
    )
    reb_rise = ComposedNode(
        x=n1_foot_x + 16.5 + _slant_dx(-0.52 * xh, sl),
        y=by - 0.52 * xh,
        primitive_id="letter_n_rebound",
        role="transition",
        emphasis=0.46,
        tension_in=1.12,
    )

    arch2_cx = n2_foot_x - 0.24 * xh + _slant_dx(-0.46 * xh, sl)
    arch2_cy = by - 0.46 * xh
    arch2_rx = 0.56 * xh
    n_arch2_crown = _elliptical_arc(
        center=(arch2_cx, arch2_cy),
        rx=arch2_rx,
        aspect=float(np.clip(asp * 0.88, 1.55, 2.10)),
        tilt_deg=axis_tilt,
        phi_start_deg=-46.0,
        phi_end_deg=44.0,
        n_pts=4,
        primitive_id="letter_n_arch2",
        role="loop",
        emphasis=1.08,
    )
    n2_mid = ComposedNode(n2_foot_x + _slant_dx(-0.40 * xh, sl), by - 0.40 * xh, "letter_n_arch2", "sweep", emphasis=1.14)
    n2_foot = ComposedNode(n2_foot_x + 8.0, by + 2.0, "letter_n_arch2", "transition", emphasis=0.54, tag="n_to_s")

    # --- 3. s: Proud, unmistakable S-inflected off-hand `s` (open upper-right bay, full lower belly) ---
    s_base_x = n2_foot_x + (0.94 + 0.08 * (asp - 2.0)) * xh * sp
    s_top_x = s_base_x + _slant_dx(-0.96 * xh, sl)

    s_cap_entry = (s_top_x - 0.16 * xh, top_y + 0.12 * xh)
    n_to_s = _sweep_arc(
        (n2_foot.x, n2_foot.y),
        s_cap_entry,
        arch_ratio=0.05,
        n_pts=3,
        primitive_id="bridge_n_to_s",
        role="transition",
        emphasis=0.44,
    )
    s_cap = [
        ComposedNode(s_top_x + 0.16 * xh, top_y - 0.05 * xh, "letter_s_cap", "loop", emphasis=0.68, tension_in=1.06, tension_out=1.10),
        ComposedNode(s_top_x + 0.26 * xh, top_y + 0.08 * xh, "letter_s_cap", "loop", emphasis=0.48, tension_in=1.12, tension_out=1.12),
        ComposedNode(s_top_x - 0.06 * xh, top_y + 0.15 * xh, "letter_s_cap", "loop", emphasis=0.60, tension_in=1.06),
    ]
    s_upper_left = ComposedNode(s_top_x - 0.30 * xh, top_y + 0.34 * xh, "letter_s_spine", "sweep", emphasis=0.90)
    s_mid = ComposedNode(s_base_x + _slant_dx(-0.46 * xh, sl) + 0.06 * xh, by - 0.44 * xh, "letter_s_spine", "sweep", emphasis=1.20, tag="s_inflection")
    s_belly_r = ComposedNode(s_base_x + 0.36 * xh, by - 0.16 * xh, "letter_s_belly", "loop", emphasis=1.16)
    s_bottom = ComposedNode(s_base_x - 0.16 * xh, by + 0.07 * xh, "letter_s_belly", "loop", emphasis=0.94, tag="s_base")

    chains = [
        e_bridge,
        e_loop,
        e_to_n,
        [n1_crown, n1_mid, n1_foot, reb_pt, reb_rise],
        n_arch2_crown,
        [n2_mid, n2_foot],
        n_to_s,
        s_cap,
        [s_upper_left, s_mid, s_belly_r, s_bottom],
    ]
    anchors = {
        "e_center": (e_cx, e_cy),
        "n1_foot": (n1_foot.x, n1_foot.y),
        "n2_foot": (n2_foot.x, n2_foot.y),
        "s_bottom": (s_bottom.x, s_bottom.y),
        "s_belly_r": (s_belly_r.x, s_belly_r.y),
        "s_crown": (s_top_x, top_y),
    }
    return chains, anchors


def _compose_forward_d(
    params: OffhandWordmarkParams,
    d_cx: float,
    d_cy: float,
) -> tuple[list[list[ComposedNode]], tuple[float, float]]:
    """Compose a closed, razor-clean forward off-hand `d`:
    tilted elliptical bowl closes cleanly against `d`'s rising ascender (`phi_start=+14° -> -286°`),
    glides up the soaring slanted ascender oval (`phi=+108° -> 0° -> -138°`), and dives in ONE
    unbroken oblique blade straight to `d`'s baseline foot.
    """
    xh = params.x_height
    by = params.baseline_y
    sl = params.slant_deg
    asp = float(np.clip(params.loop_aspect, 1.55, 2.75))
    sw = params.sweep_scale
    axis_tilt = -(90.0 - sl)

    d_bowl_rx = xh * 0.62 * (asp / 2.0) ** 0.20
    d_bowl_asp = float(np.clip(asp * 0.88, 1.58, 2.15))

    # Start at phi=+16° (tucked right onto d's slanted stem shoulder -> closed unmistakable `d`!)
    d_bowl = _elliptical_arc(
        center=(d_cx, d_cy),
        rx=d_bowl_rx,
        aspect=d_bowl_asp,
        tilt_deg=axis_tilt,
        phi_start_deg=16.0,
        phi_end_deg=-286.0,
        n_pts=8,
        primitive_id="d_bowl_ellipse",
        role="loop",
        emphasis=1.08,
        tag_first="d_entry",
    )

    asc_rx = xh * (0.94 + 0.14 * (sw - 1.0)) * (asp / 2.0) ** 0.14
    asc_asp = float(np.clip(asp * 1.18, 2.05, 2.85))
    asc_cx = d_cx + 0.22 * xh + _slant_dx(-1.16 * xh, sl)
    asc_cy = by - (1.18 + 0.10 * (sw - 1.0)) * xh
    d_asc_loop = _elliptical_arc(
        center=(asc_cx, asc_cy),
        rx=asc_rx,
        aspect=asc_asp,
        tilt_deg=axis_tilt + 3.0,
        phi_start_deg=108.0,
        phi_end_deg=-138.0,
        n_pts=7,
        primitive_id="d_ascender_oval",
        role="loop",
        emphasis=1.12,
        tag_mid="d_asc_apex",
    )

    d_foot_exit = (d_cx + 0.64 * xh, by + 0.05 * xh)
    d_spine = [
        ComposedNode(d_cx + 0.34 * xh, by - 0.06 * xh, "d_oblique_spine", "sweep", emphasis=1.06),
        ComposedNode(d_foot_exit[0], d_foot_exit[1], "d_oblique_spine", "transition", emphasis=0.56, tag="d_foot"),
    ]
    return [d_bowl, d_asc_loop, d_spine], d_foot_exit


def compose_offhand_nodes(
    params: OffhandWordmarkParams,
    profile: StyleProfile,
) -> list[ComposedNode]:
    """Compose the full single-trajectory node sequence for the requested topology."""
    xh = params.x_height
    by = params.baseline_y
    top_y = by - xh
    sl = params.slant_deg
    asp = float(np.clip(params.loop_aspect, 1.55, 2.75))
    sw = params.sweep_scale
    axis_tilt = -(90.0 - sl)

    whorl_step = float(np.clip(profile.nested_whorl.scale_step.median, 0.58, 0.74))
    arch_base = float(np.clip(profile.feather_fan.arch_over_length.median, 0.09, 0.16))

    d_cx = 236.0
    d_cy = by - 0.50 * xh
    e_x0 = d_cx + (1.32 + 0.10 * (asp - 2.0)) * xh * params.letter_spacing

    if params.topology == "whorl_whip":
        d_chains, d_foot_exit = _compose_forward_d(params, d_cx, d_cy)
        core_chains, anchors = _compose_e_n_s_core(params, profile, e_x0=e_x0, d_foot=d_foot_exit)
        s_bot = anchors["s_bottom"]

        if params.whip_mode == "diagonal_right":
            # Unmistakable S-inflected `s` firing W. E. Dennis's ascending diagonal sword-whip!
            curl_l = ComposedNode(s_bot[0] - 0.30 * xh, by - 0.05 * xh, "s_whip_launch", "loop", emphasis=0.50)
            curl_low = ComposedNode(s_bot[0] - 0.10 * xh, by + 0.28 * xh, "s_whip_launch", "loop", emphasis=0.60, tag="s_to_whip")
            whip_end = (s_bot[0] + (1.72 * sw) * xh, by - (0.48 * sw) * xh)
            whip = _sweep_arc(
                (curl_low.x, curl_low.y),
                whip_end,
                arch_ratio=-arch_base * 0.72 * sw,
                n_pts=5,
                primitive_id="s_plume_whip",
                role="sweep",
                emphasis=1.28,
                tag_mid="whip_blade",
            )
            tail_chains = [[curl_l, curl_low], whip]
        else:
            # Sweeping horizontal off-hand under-blade cradling s-n-e
            whip_end = (d_cx - 0.48 * xh * sw, by + 0.32 * xh)
            whip = _sweep_arc(
                s_bot,
                whip_end,
                arch_ratio=-arch_base * 1.06 * sw,
                n_pts=6,
                primitive_id="s_under_whip",
                role="sweep",
                emphasis=1.26,
                tag_mid="whip_blade",
            )
            tail_chains = [whip]

        return _dedup_join([*d_chains, *core_chains, *tail_chains])

    if params.topology == "canopy_sweep":
        d_foot_exit = (d_cx + 0.60 * xh, by + 0.05 * xh)
        core_chains, anchors = _compose_e_n_s_core(params, profile, e_x0=e_x0, d_foot=d_foot_exit)

        s_crown = anchors["s_crown"]
        canopy_start = (s_crown[0] + (1.02 * sw) * xh, top_y - (0.84 * sw) * xh)
        d_shoulder = (d_cx + 0.38 * xh + _slant_dx(-1.12 * xh, sl), top_y - 0.36 * xh)

        canopy = _sweep_arc(
            canopy_start,
            d_shoulder,
            arch_ratio=-arch_base * 0.94 * sw,
            n_pts=7,
            primitive_id="canopy_s_sweep",
            role="sweep",
            emphasis=1.28,
            s_wave=True,
            s_asym=-0.78,
            tag_mid="canopy_crest",
            tag_end="canopy_to_d",
        )
        d_spine_mid = ComposedNode(
            d_cx + 0.30 * xh + _slant_dx(-0.50 * xh, sl),
            by - 0.50 * xh,
            "d_oblique_spine",
            "sweep",
            emphasis=1.14,
        )
        d_bowl_rx = xh * 0.62 * (asp / 2.0) ** 0.20
        d_bowl_cw = _elliptical_arc(
            center=(d_cx - 0.04 * xh, d_cy),
            rx=d_bowl_rx,
            aspect=float(np.clip(asp * 0.88, 1.58, 2.15)),
            tilt_deg=axis_tilt,
            phi_start_deg=142.0,
            phi_end_deg=368.0,
            n_pts=7,
            primitive_id="d_bowl_ellipse",
            role="loop",
            emphasis=1.08,
        )
        d_rejoin = [
            ComposedNode(d_cx + 0.28 * xh + _slant_dx(-0.50 * xh, sl), by - 0.50 * xh, "d_spine_rejoin", "transition", emphasis=0.44, tension_out=1.12),
            ComposedNode(d_cx + 0.26 * xh, by - 0.06 * xh, "d_spine_rejoin", "transition", emphasis=0.46, tension_in=1.12),
            ComposedNode(d_foot_exit[0], d_foot_exit[1], "d_spine_rejoin", "transition", emphasis=0.56, tag="d_foot"),
        ]
        # Clean open tapered curl tucked gracefully inside s's lower-left bay (no extra crossing!)
        s_bot = anchors["s_bottom"]
        s_tail = [
            ComposedNode(s_bot[0] - 0.30 * xh, by - 0.14 * xh, "s_taper_exit", "sweep", emphasis=0.54),
        ]
        return _dedup_join([canopy, [d_spine_mid], d_bowl_cw, d_rejoin, *core_chains, s_tail])

    # --- TOPOLOGY C: Forward Tilted d-e-n-s -> Grand Overhead Framing Oval Return ---
    d_chains, d_foot_exit = _compose_forward_d(params, d_cx, d_cy)
    core_chains, anchors = _compose_e_n_s_core(params, profile, e_x0=e_x0, d_foot=d_foot_exit)
    s_bot = anchors["s_bottom"]
    s_belly_r = anchors["s_belly_r"]

    launch_nodes = [
        ComposedNode(s_bot[0] - 0.30 * xh, by - 0.06 * xh, "return_launch", "transition", emphasis=0.48),
        ComposedNode(s_bot[0] - 0.14 * xh, by + 0.28 * xh, "return_launch", "transition", emphasis=0.54),
    ]
    frame_cx = 0.5 * (d_cx + s_belly_r[0]) + 0.14 * xh
    frame_cy = by - (0.64 + 0.07 * sw) * xh
    frame_rx = (0.52 * (s_belly_r[0] - d_cx) + 0.92 * xh) * sw
    frame_aspect = float(np.clip(asp * (0.98 + 0.08 * (1.0 / whorl_step - 1.5)), 1.85, 2.55))
    framing_arc = _elliptical_arc(
        center=(frame_cx, frame_cy),
        rx=frame_rx,
        aspect=frame_aspect,
        tilt_deg=-6.0,
        phi_start_deg=56.0,
        phi_end_deg=-152.0,
        n_pts=9,
        primitive_id="framing_return_oval",
        role="loop",
        emphasis=1.26,
        tag_first="s_to_frame",
        tag_mid="frame_crest",
    )
    return _dedup_join([*d_chains, *core_chains, launch_nodes, framing_arc])


def build_offhand_document(
    params: OffhandWordmarkParams,
    profile: StyleProfile,
) -> tuple[DeplumeDocument, list[ComposedNode]]:
    """Build an editable `deplume.v1` document with ONE open continuous `StrokeSpec`
    governed strictly by `offhand_ornamental_v1.style.json`.
    """
    nodes = compose_offhand_nodes(params, profile)
    knots = [
        KnotSpec(
            x=round(nd.x, 3),
            y=round(nd.y, 3),
            pressure=round(float(np.clip(nd.emphasis * 0.55, 0.15, 1.2)), 4),
            point_type="smooth",
            tension_in=nd.tension_in,
            tension_out=nd.tension_out,
        )
        for nd in nodes
    ]

    spine_segs = solve_hobby_spline(knots, closed=False)
    seg_lens = [max(s.length(), 1e-6) for s in spine_segs]
    knot_s = np.concatenate([[0.0], np.cumsum(seg_lens)])
    tot_len = float(knot_s[-1])
    knot_u = knot_s / max(tot_len, 1e-9)

    samples_per_seg = 37
    c_list, T_list, k_list, s_list = [], [], [], []
    for idx, seg in enumerate(spine_segs):
        ts = np.linspace(0.0, 1.0, samples_per_seg)
        c_pts = seg.points_vec(ts)
        c_d1 = seg.deriv_vec(ts)
        sp = np.maximum(np.abs(c_d1), 1e-9)
        T = c_d1 / sp
        if abs(c_d1[0]) < 1e-7:
            T[0] = seg.unit_tangent(0.0)
        if abs(c_d1[-1]) < 1e-7:
            T[-1] = seg.unit_tangent(1.0)
        kappa = seg.curvature_vec(ts)
        seg_ds = np.abs(np.diff(c_pts))
        local_s = np.concatenate([[0.0], np.cumsum(seg_ds)])
        s_glob = knot_s[idx] + local_s * (seg_lens[idx] / max(float(local_s[-1]), 1e-9))
        if idx > 0:
            c_pts, T, kappa, s_glob = c_pts[1:], T[1:], kappa[1:], s_glob[1:]
        c_list.append(c_pts)
        T_list.append(T)
        k_list.append(kappa)
        s_list.append(s_glob)

    T_all = np.concatenate(T_list)
    kappa_all = np.concatenate(k_list)
    s_all = np.concatenate(s_list)
    u_all = np.clip(s_all / max(float(s_all[-1]), 1e-9), 0.0, 1.0)
    theta_all = np.arctan2(T_all.imag, T_all.real)

    emp_knots = np.array([nd.emphasis for nd in nodes], dtype=np.float64)
    emp_eval = np.clip(PchipInterpolator(knot_u, emp_knots)(u_all), 0.35, 1.60)

    nd = profile.nib_dynamics
    nib_rad = math.radians(params.nib_angle_deg)
    gamma = float(nd.nib_exponent)
    law = nd.two_factor_width_law
    r2_w = float(np.clip(law.r2_joint * 1.5, 0.0, 0.65))

    kn_local = np.clip(kappa_all * 280.0, -15.0, 15.0)
    dir_feat = np.abs(np.sin(theta_all - nib_rad)) ** gamma
    dir_ratio = 1.0 + (params.contrast_target - 1.0) * dir_feat

    law_ratios = np.array(
        [law.predict_width_ratio(float(th), float(kn), params.nib_angle_deg, gamma) for th, kn in zip(theta_all, kn_local)],
        dtype=np.float64,
    )
    combined_ratio = r2_w * law_ratios + (1.0 - r2_w) * dir_ratio
    combined_ratio = 1.0 + (combined_ratio - 1.0) * emp_eval

    full_w = np.clip(params.hairline_px * combined_ratio, params.hairline_px * 0.85, params.max_shade_px)

    asym_slope = float(np.clip(nd.asymmetry_vs_signed_kappa.slope, -0.025, 0.025))
    asym_base = float(np.clip(nd.asymmetry_vs_signed_kappa.intercept, -0.18, 0.18))
    asym = np.clip(asym_base + asym_slope * kn_local, -0.28, 0.28)
    hl = full_w * (0.5 + 0.5 * asym)
    hr = full_w * (0.5 - 0.5 * asym)

    guard = params.inner_radius_guard
    max_in_l = np.where(kappa_all > 1e-4, guard / np.maximum(kappa_all, 1e-4), 1e6)
    max_in_r = np.where(kappa_all < -1e-4, guard / np.maximum(-kappa_all, 1e-4), 1e6)
    hl = np.minimum(hl, max_in_l)
    hr = np.minimum(hr, max_in_r)

    sigma = 3.6
    rad = 11
    gx = np.arange(-rad, rad + 1, dtype=np.float64)
    kern = np.exp(-0.5 * (gx / sigma) ** 2)
    kern /= kern.sum()
    hl = np.minimum(np.maximum(np.convolve(np.pad(hl, rad, mode="edge"), kern, mode="valid"), 0.42 * params.hairline_px), max_in_l)
    hr = np.minimum(np.maximum(np.convolve(np.pad(hr, rad, mode="edge"), kern, mode="valid"), 0.42 * params.hairline_px), max_in_r)

    u_grid = np.linspace(0.0, 1.0, 200)
    u_merged = [0.0]
    for ui in sorted(set(u_grid.tolist() + [round(float(x), 5) for x in knot_u])):
        if ui - u_merged[-1] >= 0.0038 and (1.0 - ui) >= 0.0038:
            u_merged.append(ui)
    u_merged.append(1.0)
    u_arr = np.asarray(u_merged, dtype=np.float64)
    wl_samp = np.interp(u_arr, u_all, hl)
    wr_samp = np.interp(u_arr, u_all, hr)
    width_profile = [
        WidthSample(u=round(float(ui), 5), wl=round(float(wli), 4), wr=round(float(wri), 4))
        for ui, wli, wri in zip(u_arr, wl_samp, wr_samp)
    ]

    tf_s = float(np.clip(nd.start_taper_fraction.median * 0.55, 0.025, 0.08))
    tf_e = float(np.clip(nd.end_taper_fraction.median * 0.85, 0.035, 0.11))
    tip_r = max(0.32, 0.22 * params.hairline_px)

    pen = build_profile_pen(profile, scale_px=180.0, pen_id=f"{params.id}_pen")
    pen.nib_angle_deg = round(params.nib_angle_deg, 2)
    pen.hairline_width = round(params.hairline_px, 3)
    pen.max_width = round(params.max_shade_px, 3)

    knot_meta = [
        {
            "knot_index": i,
            "primitive_id": nd.primitive_id,
            "role": nd.role,
            "tag": nd.tag,
            "u": round(float(knot_u[i]), 5),
        }
        for i, nd in enumerate(nodes)
    ]

    stroke = StrokeSpec(
        id=f"{params.id}_trajectory",
        group="wordmark",
        pen_id=pen.id,
        knots=knots,
        closed=False,
        width_profile=width_profile,
        start_terminal=TerminalSpec(kind="taper", tip_radius=round(tip_r, 3), taper_fraction=round(tf_s, 3)),
        end_terminal=TerminalSpec(kind="taper", tip_radius=round(tip_r, 3), taper_fraction=round(tf_e, 3)),
        width_scale=1.0,
        metadata={
            "single_continuous_open_trajectory": True,
            "styled_by_profile": profile.name,
            "style_profile_version": profile.version,
            "construction_params": asdict(params),
            "knot_primitives": knot_meta,
        },
    )

    doc = DeplumeDocument(
        name=params.id,
        description=f"{params.title} — {params.subtitle}",
        canvas=CanvasSpec(
            width=params.canvas_width,
            height=params.canvas_height,
            background="#fdfdfc",
            ink_color="#141414",
        ),
        pens=[pen],
        strokes=[stroke],
        metadata={
            "deplume_pin": "018245ad",
            "style_profile": profile.name,
            "style_profile_version": profile.version,
            "construction_params": asdict(params),
        },
    )
    return doc, nodes


def render_nonzero_svg(
    doc: DeplumeDocument,
    *,
    background: str = "#fdfdfc",
    ink_color: str = "#141414",
    padding: float | None = None,
    fit_tol: float = 0.12,
    samples_per_seg: int = 33,
) -> tuple[str, ExpandedStroke]:
    """Expand the single open `StrokeSpec` via Deplume and serialize with `fill-rule="nonzero"`."""
    assert len(doc.strokes) == 1 and not doc.strokes[0].closed
    st = doc.strokes[0]
    pen = doc.pen_map()[st.pen_id]
    exp = expand_stroke(st, pen, fit_tol=fit_tol, samples_per_seg=samples_per_seg)
    d = cubics_to_svg_d(exp.contours, closed=True)

    if padding is not None:
        pts = np.array(
            [[seg.point(t).real, seg.point(t).imag] for c in exp.contours for seg in c for t in (0.0, 0.25, 0.5, 0.75, 1.0)],
            dtype=np.float64,
        )
        xmin, ymin = float(pts[:, 0].min()) - padding, float(pts[:, 1].min()) - padding
        xmax, ymax = float(pts[:, 0].max()) + padding, float(pts[:, 1].max()) + padding
        vw, vh = xmax - xmin, ymax - ymin
        vb = f"{xmin:.2f} {ymin:.2f} {vw:.2f} {vh:.2f}"
        w_attr, h_attr = vw, vh
        bg_rect = f'  <rect x="{xmin:.2f}" y="{ymin:.2f}" width="{vw:.2f}" height="{vh:.2f}" fill="{background}"/>'
    else:
        w_attr, h_attr = doc.canvas.width, doc.canvas.height
        vb = f"0 0 {w_attr:.2f} {h_attr:.2f}"
        bg_rect = f'  <rect width="100%" height="100%" fill="{background}"/>'

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_attr:.0f}" height="{h_attr:.0f}" viewBox="{vb}">',
    ]
    if background and background.lower() != "none":
        lines.append(bg_rect)
    lines.append(
        f'  <path id="{exp.stroke_id}" data-group="{exp.group}" d="{d}" fill="{ink_color}" fill-rule="nonzero"/>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n", exp


def audit_wordmark_and_profile(
    doc: DeplumeDocument,
    profile: StyleProfile,
    *,
    fit_tol: float = 0.12,
    samples_per_seg: int = 33,
) -> dict[str, Any]:
    """Check trajectory continuity, C2 width continuity, self-crossings, outline smoothness,
    and Deplume `check_profile_constraints` conformance (whole stroke + constituent primitives).
    """
    assert len(doc.strokes) == 1 and not doc.strokes[0].closed and len(doc.rules) == 0
    st = doc.strokes[0]
    pen = doc.pen_map()[st.pen_id]
    exp = expand_stroke(st, pen, fit_tol=fit_tol, samples_per_seg=samples_per_seg)
    segs = exp.spine_segs
    km_by_idx = {km["knot_index"]: km for km in st.metadata.get("knot_primitives", [])}

    pos_jumps, tan_jumps, kappa_jumps = [], [], []
    tagged = []
    for i in range(1, len(segs)):
        s_prev, s_next = segs[i - 1], segs[i]
        dp = abs(s_next.p0 - s_prev.p3)
        t_in, t_out = s_prev.unit_tangent(1.0), s_next.unit_tangent(0.0)
        dth = abs(math.degrees(wrap_pi(math.atan2(t_out.imag, t_out.real) - math.atan2(t_in.imag, t_in.real))))
        k_in = float(s_prev.curvature_vec(np.array([1.0]))[0])
        k_out = float(s_next.curvature_vec(np.array([0.0]))[0])
        dk = abs(k_out - k_in)
        pos_jumps.append(float(dp))
        tan_jumps.append(float(dth))
        kappa_jumps.append(float(dk))
        km = km_by_idx.get(i, {})
        if km.get("tag"):
            tagged.append(
                {
                    "tag": km["tag"],
                    "u": km.get("u", 0.0),
                    "pos_jump_px": round(float(dp), 6),
                    "tangent_jump_deg": round(float(dth), 5),
                    "kappa_jump": round(float(dk), 6),
                }
            )

    s = exp.arc_s
    L = float(s[-1])
    w_tot = exp.half_widths_l + exp.half_widths_r
    dw_ds = np.gradient(w_tot, s)
    k_list = [seg.curvature_vec(np.linspace(0, 1, samples_per_seg))[1 if idx > 0 else 0 :] for idx, seg in enumerate(segs)]
    kappa_all = np.concatenate(k_list)
    rho_l = np.where(kappa_all > 1e-4, exp.half_widths_l * kappa_all, 0.0)
    rho_r = np.where(kappa_all < -1e-4, exp.half_widths_r * (-kappa_all), 0.0)
    max_rho = float(max(np.max(rho_l), np.max(rho_r)))
    clamped = int(np.sum((rho_l >= 0.85) | (rho_r >= 0.85)))

    pts_xy = np.column_stack([exp.spine_pts.real, exp.spine_pts.imag])
    step = max(1, len(pts_xy) // 360)
    sp_sub = pts_xy[::step]
    w_sub = w_tot[::step]
    crossings = []
    for i in range(len(sp_sub) - 1):
        a0, a1 = sp_sub[i], sp_sub[i + 1]
        va = a1 - a0
        na = float(np.hypot(va[0], va[1]))
        if na < 1e-6:
            continue
        seg_a = LineString([a0, a1])
        for j in range(i + 12, len(sp_sub) - 1):
            b0, b1 = sp_sub[j], sp_sub[j + 1]
            if max(a0[0], a1[0]) < min(b0[0], b1[0]) or min(a0[0], a1[0]) > max(b0[0], b1[0]):
                continue
            if max(a0[1], a1[1]) < min(b0[1], b1[1]) or min(a0[1], a1[1]) > max(b0[1], b1[1]):
                continue
            seg_b = LineString([b0, b1])
            if seg_a.intersects(seg_b):
                inter = seg_a.intersection(seg_b)
                if inter.geom_type == "Point":
                    vb = b1 - b0
                    nb = float(np.hypot(vb[0], vb[1]))
                    ang = math.degrees(math.acos(min(1.0, abs(float(np.dot(va, vb) / max(na * nb, 1e-9))))))
                    if not any(math.hypot(inter.x - c["x"], inter.y - c["y"]) < 10.0 for c in crossings):
                        w1, w2 = float(w_sub[i]), float(w_sub[j])
                        crossings.append(
                            {
                                "x": round(float(inter.x), 2),
                                "y": round(float(inter.y), 2),
                                "angle_deg": round(ang, 1),
                                "width_contrast": round(max(w1, w2) / max(min(w1, w2), 0.3), 2),
                            }
                        )

    contour = exp.contours[0]
    kinks = []
    for idx in range(len(contour)):
        s1, s2 = contour[idx], contour[(idx + 1) % len(contour)]
        gap = abs(s2.p0 - s1.p3)
        t1, t2 = s1.unit_tangent(1.0), s2.unit_tangent(0.0)
        ang = abs(math.degrees(wrap_pi(math.atan2(t2.imag, t2.real) - math.atan2(t1.imag, t1.real))))
        d_s = abs(s1.p3 - exp.spine_pts[0])
        d_e = abs(s1.p3 - exp.spine_pts[-1])
        near_tip = (d_s < max(w_tot[0] * 4.0, 20.0)) or (d_e < max(w_tot[-1] * 4.0, 20.0))
        if gap > 0.05 or (ang > 12.0 and not near_tip):
            kinks.append({"seg": idx, "x": round(float(s1.p3.real), 1), "y": round(float(s1.p3.imag), 1), "turn_deg": round(ang, 2)})

    whole_report = check_profile_constraints(doc, profile)

    prim_strokes: list[StrokeSpec] = []
    knot_prims = st.metadata.get("knot_primitives", [])
    if knot_prims:
        groups: list[tuple[str, list[int]]] = []
        for km in knot_prims:
            pid = km["primitive_id"]
            if not groups or groups[-1][0] != pid:
                groups.append((pid, [km["knot_index"]]))
            else:
                groups[-1][1].append(km["knot_index"])
        u_wp_all = np.array([wp.u for wp in st.width_profile])
        wl_wp_all = np.array([wp.wl for wp in st.width_profile])
        wr_wp_all = np.array([wp.wr for wp in st.width_profile])
        for g_idx, (pid, idxs) in enumerate(groups):
            i0 = max(0, idxs[0] - 1) if g_idx > 0 else idxs[0]
            i1 = idxs[-1]
            if i1 - i0 < 2:
                continue
            u0 = float(knot_prims[i0]["u"])
            u1 = float(knot_prims[i1]["u"])
            if u1 - u0 < 0.02:
                continue
            us_local = np.linspace(0.0, 1.0, 24)
            u_glob = u0 + us_local * (u1 - u0)
            wp_sub = [
                WidthSample(
                    u=round(float(ul), 5),
                    wl=round(float(np.interp(ug, u_wp_all, wl_wp_all)), 4),
                    wr=round(float(np.interp(ug, u_wp_all, wr_wp_all)), 4),
                )
                for ul, ug in zip(us_local, u_glob)
            ]
            prim_strokes.append(
                StrokeSpec(
                    id=f"prim_{g_idx:02d}_{pid}",
                    group=pid,
                    pen_id=st.pen_id,
                    knots=st.knots[i0 : i1 + 1],
                    closed=False,
                    width_profile=wp_sub,
                    start_terminal=st.start_terminal,
                    end_terminal=st.end_terminal,
                )
            )
    prim_doc = DeplumeDocument(
        name=f"{doc.name}_primitives_eval",
        canvas=doc.canvas,
        pens=doc.pens,
        strokes=prim_strokes or [st],
    )
    prim_report = check_profile_constraints(prim_doc, profile)

    c_pts = np.array([[seg.point(t).real, seg.point(t).imag] for seg in contour for t in (0.0, 0.5)])
    ink_w = float(c_pts[:, 0].max() - c_pts[:, 0].min())
    ink_h = float(c_pts[:, 1].max() - c_pts[:, 1].min())

    return {
        "name": doc.name,
        "single_open_stroke": True,
        "knot_count": len(st.knots),
        "arc_length_px": round(L, 1),
        "ink_width_px": round(ink_w, 1),
        "ink_height_px": round(ink_h, 1),
        "aspect_ratio": round(ink_w / max(ink_h, 1.0), 3),
        "max_pos_jump_px": round(max(pos_jumps, default=0.0), 6),
        "max_tangent_jump_deg": round(max(tan_jumps, default=0.0), 5),
        "median_kappa_jump": round(float(np.median(kappa_jumps)) if kappa_jumps else 0.0, 6),
        "max_abs_dw_ds": round(float(np.max(np.abs(dw_ds))), 4),
        "width_min_px": round(float(np.min(w_tot)), 2),
        "width_p10_px": round(float(np.percentile(w_tot, 10)), 2),
        "width_p90_px": round(float(np.percentile(w_tot, 90)), 2),
        "width_max_px": round(float(np.max(w_tot)), 2),
        "width_contrast_p90_p10": round(float(np.percentile(w_tot, 90) / max(np.percentile(w_tot, 10), 0.2)), 2),
        "max_inner_rho": round(max_rho, 4),
        "clamped_samples": clamped,
        "boundary_kink_count": len(kinks),
        "boundary_kinks": kinks[:6],
        "crossing_count": len(crossings),
        "median_crossing_angle_deg": round(float(np.median([c["angle_deg"] for c in crossings])), 1) if crossings else 0.0,
        "min_crossing_angle_deg": round(float(min(c["angle_deg"] for c in crossings)), 1) if crossings else 0.0,
        "crossings": crossings,
        "tagged_transitions": tagged,
        "profile_whole_score": whole_report.overall_score,
        "profile_whole_passed": whole_report.passed,
        "profile_whole_checks": [c.model_dump() for c in whole_report.checks],
        "profile_primitives_score": prim_report.overall_score,
        "profile_primitives_passed": prim_report.passed,
        "profile_primitives_checks": [c.model_dump() for c in prim_report.checks],
        "pass_continuity_and_outline": (
            max(pos_jumps, default=0.0) < 1e-4
            and max(tan_jumps, default=0.0) < 0.05
            and max_rho < 0.78
            and clamped == 0
            and len(kinks) == 0
        ),
    }
