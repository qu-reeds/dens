"""JSON spec schema, skia-pathops union, and SVG / diagnostic exporters."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import pathops

from .geometry import CalligraphicPen, CubicSeg, SpineKnot
from .stroke import StrokeSpec, TerminalSpec, expand_stroke


@dataclass
class LigatureSpec:
    name: str
    description: str
    width: int
    height: int
    pen: CalligraphicPen
    joins: dict[str, tuple[float, float]] = field(default_factory=dict)
    strokes: list[StrokeSpec] = field(default_factory=list)
    extra_ellipses: list[dict] = field(default_factory=list)  # optional standalone balls if ever needed
    metadata: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "LigatureSpec":
        pen_d = data["pen"]
        pen = CalligraphicPen(
            vertical=float(pen_d["vertical"]),
            contrast=float(pen_d["contrast"]),
            angle_deg=float(pen_d["angle_deg"]),
        )
        joins = {k: (float(v[0]), float(v[1])) for k, v in data.get("joins", {}).items()}

        def parse_cap(d: dict | None) -> TerminalSpec:
            if not d:
                return TerminalSpec(kind="round")
            return TerminalSpec(
                kind=d.get("kind", "round"),
                cx=float(d.get("cx", 0.0)),
                cy=float(d.get("cy", 0.0)),
                rx=float(d.get("rx", 20.0)),
                ry=float(d.get("ry", 20.0)),
                angle_deg=float(d.get("angle_deg", 0.0)),
                phi_l_deg=None if d.get("phi_l_deg") is None else float(d["phi_l_deg"]),
                phi_r_deg=None if d.get("phi_r_deg") is None else float(d["phi_r_deg"]),
                neck_t_l=float(d.get("neck_t_l", 0.42)),
                neck_t_r=float(d.get("neck_t_r", 0.42)),
                bulb_t_l=float(d.get("bulb_t_l", 0.42)),
                bulb_t_r=float(d.get("bulb_t_r", 0.42)),
            )

        strokes: list[StrokeSpec] = []
        for st_d in data["strokes"]:
            knots: list[SpineKnot] = []
            for kd in st_d["knots"]:
                join_name = kd.get("join")
                if join_name is not None and join_name in joins:
                    jx, jy = joins[join_name]
                    x = jx + float(kd.get("dx", 0.0))
                    y = jy + float(kd.get("dy", 0.0))
                else:
                    x = float(kd["x"])
                    y = float(kd["y"])
                w_def = float(kd.get("w", 1.0))
                knots.append(
                    SpineKnot(
                        x=x,
                        y=y,
                        wl=float(kd.get("wl", w_def)),
                        wr=float(kd.get("wr", w_def)),
                        point_type=kd.get("point_type", "smooth"),
                        in_angle_deg=None if kd.get("in_angle_deg") is None else float(kd["in_angle_deg"]),
                        out_angle_deg=None if kd.get("out_angle_deg") is None else float(kd["out_angle_deg"]),
                        tension_in=float(kd.get("tension_in", kd.get("tension", 1.0))),
                        tension_out=float(kd.get("tension_out", kd.get("tension", 1.0))),
                        join=join_name,
                    )
                )
            strokes.append(
                StrokeSpec(
                    name=st_d["name"],
                    knots=knots,
                    start_cap=parse_cap(st_d.get("start_cap")),
                    end_cap=parse_cap(st_d.get("end_cap")),
                    scale=float(st_d.get("scale", 1.0)),
                    fixed_width=None if st_d.get("fixed_width") is None else float(st_d["fixed_width"]),
                )
            )
        return cls(
            name=data.get("name", "ligature"),
            description=data.get("description", ""),
            width=int(data.get("width", 740)),
            height=int(data.get("height", 576)),
            pen=pen,
            joins=joins,
            strokes=strokes,
            extra_ellipses=list(data.get("extra_ellipses", [])),
            metadata=dict(data.get("metadata", {})),
        )

    @classmethod
    def load(cls, path: Path | str) -> "LigatureSpec":
        return cls.from_dict(json.loads(Path(path).read_text()))

    def to_dict(self) -> dict:
        def cap_dict(c: TerminalSpec) -> dict:
            if c.kind != "teardrop":
                return {"kind": c.kind}
            out = {
                "kind": "teardrop",
                "cx": round(c.cx, 3),
                "cy": round(c.cy, 3),
                "rx": round(c.rx, 3),
                "ry": round(c.ry, 3),
                "angle_deg": round(c.angle_deg, 2),
                "neck_t_l": round(c.neck_t_l, 3),
                "neck_t_r": round(c.neck_t_r, 3),
                "bulb_t_l": round(c.bulb_t_l, 3),
                "bulb_t_r": round(c.bulb_t_r, 3),
            }
            if c.phi_l_deg is not None:
                out["phi_l_deg"] = round(c.phi_l_deg, 2)
            if c.phi_r_deg is not None:
                out["phi_r_deg"] = round(c.phi_r_deg, 2)
            return out

        strokes_out = []
        for st in self.strokes:
            knots_out = []
            for k in st.knots:
                kd: dict = {}
                if k.join is not None and k.join in self.joins:
                    kd["join"] = k.join
                    jx, jy = self.joins[k.join]
                    if abs(k.x - jx) > 1e-4 or abs(k.y - jy) > 1e-4:
                        kd["dx"] = round(k.x - jx, 3)
                        kd["dy"] = round(k.y - jy, 3)
                else:
                    kd["x"] = round(k.x, 3)
                    kd["y"] = round(k.y, 3)
                kd["wl"] = round(k.wl, 4)
                kd["wr"] = round(k.wr, 4)
                if k.point_type != "smooth":
                    kd["point_type"] = k.point_type
                if k.in_angle_deg is not None:
                    kd["in_angle_deg"] = round(k.in_angle_deg, 2)
                if k.out_angle_deg is not None:
                    kd["out_angle_deg"] = round(k.out_angle_deg, 2)
                if abs(k.tension_in - 1.0) > 1e-4:
                    kd["tension_in"] = round(k.tension_in, 3)
                if abs(k.tension_out - 1.0) > 1e-4:
                    kd["tension_out"] = round(k.tension_out, 3)
                knots_out.append(kd)
            sd: dict = {
                "name": st.name,
                "start_cap": cap_dict(st.start_cap),
                "end_cap": cap_dict(st.end_cap),
                "knots": knots_out,
            }
            if abs(st.scale - 1.0) > 1e-4:
                sd["scale"] = round(st.scale, 4)
            if st.fixed_width is not None:
                sd["fixed_width"] = round(st.fixed_width, 3)
            strokes_out.append(sd)

        out = {
            "name": self.name,
            "description": self.description,
            "width": self.width,
            "height": self.height,
            "pen": {
                "vertical": round(self.pen.vertical, 3),
                "contrast": round(self.pen.contrast, 4),
                "angle_deg": round(self.pen.angle_deg, 2),
            },
            "joins": {k: [round(v[0], 3), round(v[1], 3)] for k, v in self.joins.items()},
            "strokes": strokes_out,
        }
        if self.extra_ellipses:
            out["extra_ellipses"] = self.extra_ellipses
        if self.metadata:
            out["metadata"] = self.metadata
        return out

    def save(self, path: Path | str) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2) + "\n")


def contour_to_skia(segs: list[CubicSeg]) -> pathops.Path:
    sk = pathops.Path()
    if not segs:
        return sk
    sk.moveTo(segs[0].p0.real, segs[0].p0.imag)
    for s in segs:
        if s.is_line:
            sk.lineTo(s.p3.real, s.p3.imag)
        else:
            sk.cubicTo(s.p1.real, s.p1.imag, s.p2.real, s.p2.imag, s.p3.real, s.p3.imag)
    sk.close()
    return sk


def ellipse_to_skia(cx: float, cy: float, rx: float, ry: float, angle_deg: float) -> pathops.Path:
    k = 4.0 * (math.sqrt(2.0) - 1.0) / 3.0
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)

    def pt(u: float, v: float) -> tuple[float, float]:
        return (cx + u * ct - v * st, cy + u * st + v * ct)

    sk = pathops.Path()
    sk.moveTo(*pt(rx, 0))
    sk.cubicTo(*pt(rx, ry * k), *pt(rx * k, ry), *pt(0, ry))
    sk.cubicTo(*pt(-rx * k, ry), *pt(-rx, ry * k), *pt(-rx, 0))
    sk.cubicTo(*pt(-rx, -ry * k), *pt(-rx * k, -ry), *pt(0, -ry))
    sk.cubicTo(*pt(rx * k, -ry), *pt(rx, -ry * k), *pt(rx, 0))
    sk.close()
    return sk


def skia_to_svg_d(sk: pathops.Path) -> str:
    parts: list[str] = []
    for verb, pts in sk:
        if verb == pathops.PathVerb.MOVE:
            parts.append(f"M{pts[0][0]:.3f} {pts[0][1]:.3f}")
        elif verb == pathops.PathVerb.LINE:
            parts.append(f"L{pts[0][0]:.3f} {pts[0][1]:.3f}")
        elif verb == pathops.PathVerb.CUBIC:
            parts.append(
                f"C{pts[0][0]:.3f} {pts[0][1]:.3f} {pts[1][0]:.3f} {pts[1][1]:.3f} {pts[2][0]:.3f} {pts[2][1]:.3f}"
            )
        elif verb == pathops.PathVerb.QUAD:
            parts.append(f"Q{pts[0][0]:.3f} {pts[0][1]:.3f} {pts[1][0]:.3f} {pts[1][1]:.3f}")
        elif verb == pathops.PathVerb.CLOSE:
            parts.append("Z")
    return " ".join(parts)


def segs_to_svg_d(segs: list[CubicSeg], closed: bool = False) -> str:
    if not segs:
        return ""
    parts = [f"M{segs[0].p0.real:.3f} {segs[0].p0.imag:.3f}"]
    for s in segs:
        if s.is_line:
            parts.append(f"L{s.p3.real:.3f} {s.p3.imag:.3f}")
        else:
            parts.append(
                f"C{s.p1.real:.3f} {s.p1.imag:.3f} {s.p2.real:.3f} {s.p2.imag:.3f} {s.p3.real:.3f} {s.p3.imag:.3f}"
            )
    if closed:
        parts.append("Z")
    return " ".join(parts)


def build_ligature_paths(
    spec: LigatureSpec,
    fit_tol: float = 0.12,
) -> tuple[pathops.Path, list[tuple[StrokeSpec, list[CubicSeg], list[CubicSeg]]]]:
    """Expand every stroke in `spec` and boolean-union into a single clean outline path."""
    expanded: list[tuple[StrokeSpec, list[CubicSeg], list[CubicSeg]]] = []
    acc: pathops.Path | None = None

    for st in spec.strokes:
        contour, spine = expand_stroke(st, spec.pen, fit_tol=fit_tol)
        expanded.append((st, contour, spine))
        sk = contour_to_skia(contour)
        if len(list(sk)) == 0:
            continue
        clean = pathops.simplify(sk, fix_winding=True, keep_starting_points=False)
        acc = clean if acc is None else pathops.op(acc, clean, pathops.PathOp.UNION)

    for el in spec.extra_ellipses:
        sk = ellipse_to_skia(el["cx"], el["cy"], el["rx"], el["ry"], el.get("angle_deg", 0.0))
        clean = pathops.simplify(sk, fix_winding=True, keep_starting_points=False)
        acc = clean if acc is None else pathops.op(acc, clean, pathops.PathOp.UNION)

    if acc is None:
        return pathops.Path(), expanded
    merged = pathops.simplify(acc, fix_winding=True, keep_starting_points=False)
    return merged, expanded


def render_svg(
    spec: LigatureSpec,
    fill: str = "#000000",
    background: str | None = None,
    fit_tol: float = 0.12,
) -> str:
    """Render a clean standalone SVG document for `spec`."""
    merged, _ = build_ligature_paths(spec, fit_tol=fit_tol)
    d = skia_to_svg_d(merged)
    bg_elem = (
        f'  <rect width="{spec.width}" height="{spec.height}" fill="{background}"/>\n'
        if background
        else ""
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec.width}" height="{spec.height}" '
        f'viewBox="0 0 {spec.width} {spec.height}">\n'
        f"{bg_elem}"
        f'  <path d="{d}" fill="{fill}" fill-rule="nonzero"/>\n'
        f"</svg>\n"
    )


def render_debug_svg(spec: LigatureSpec, fit_tol: float = 0.12) -> str:
    """Render diagnostic SVG showing filled silhouette (light gray), colored spines,
    asymmetric left/right width bars (cyan=wl, orange=wr), teardrop ellipses, and shared joins.
    """
    merged, expanded = build_ligature_paths(spec, fit_tol=fit_tol)
    d_fill = skia_to_svg_d(merged)
    colors = ["#dc2626", "#2563eb", "#059669", "#9333ea", "#d97706", "#0891b2"]

    elems = [
        f'  <rect width="{spec.width}" height="{spec.height}" fill="#ffffff"/>',
        f'  <path d="{d_fill}" fill="#d4d4d8" stroke="#52525b" stroke-width="0.8"/>',
    ]

    for idx, (st, _contour, spine) in enumerate(expanded):
        col = colors[idx % len(colors)]
        d_sp = segs_to_svg_d(spine, closed=False)
        elems.append(f'  <path d="{d_sp}" fill="none" stroke="{col}" stroke-width="2.0" stroke-linecap="round"/>')
        # Width bars at each knot
        n = len(st.knots)
        for i, k in enumerate(st.knots):
            if i == 0 and spine:
                t = spine[0].unit_tangent(0.0)
            elif i == n - 1 and spine:
                t = spine[-1].unit_tangent(1.0)
            else:
                t = spine[min(i, len(spine) - 1)].unit_tangent(0.0)
            nl = 1j * t
            bh = (st.fixed_width * 0.5 if st.fixed_width else spec.pen.half_width(t.real, t.imag)) * st.scale
            pl = complex(k.x, k.y) + nl * (bh * k.wl)
            pr = complex(k.x, k.y) - nl * (bh * k.wr)
            elems.append(f'  <line x1="{k.x:.2f}" y1="{k.y:.2f}" x2="{pl.real:.2f}" y2="{pl.imag:.2f}" stroke="#0ea5e9" stroke-width="1.4"/>')
            elems.append(f'  <line x1="{k.x:.2f}" y1="{k.y:.2f}" x2="{pr.real:.2f}" y2="{pr.imag:.2f}" stroke="#f97316" stroke-width="1.4"/>')
            elems.append(f'  <circle cx="{k.x:.2f}" cy="{k.y:.2f}" r="3.0" fill="{col}" stroke="#ffffff" stroke-width="0.8"/>')
        for cap in (st.start_cap, st.end_cap):
            if cap.kind == "teardrop":
                elems.append(
                    f'  <ellipse cx="{cap.cx:.2f}" cy="{cap.cy:.2f}" rx="{cap.rx:.2f}" ry="{cap.ry:.2f}" '
                    f'transform="rotate({cap.angle_deg:.2f} {cap.cx:.2f} {cap.cy:.2f})" '
                    f'fill="none" stroke="#7c3aed" stroke-width="1.3" stroke-dasharray="4 3"/>'
                )

    for jname, (jx, jy) in spec.joins.items():
        elems.append(
            f'  <rect x="{jx - 4.5:.2f}" y="{jy - 4.5:.2f}" width="9" height="9" '
            f'transform="rotate(45 {jx:.2f} {jy:.2f})" fill="#fde047" stroke="#000000" stroke-width="1.0"/>'
        )
        elems.append(
            f'  <text x="{jx + 7:.2f}" y="{jy - 6:.2f}" font-family="sans-serif" font-size="11" '
            f'font-weight="bold" fill="#000000">{jname}</text>'
        )

    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec.width}" height="{spec.height}" '
        f'viewBox="0 0 {spec.width} {spec.height}">\n'
        + "\n".join(elems)
        + "\n</svg>\n"
    )
