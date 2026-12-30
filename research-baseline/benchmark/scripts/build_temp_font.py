#!/usr/bin/env python3
"""Compile a reference outline SVG into exact OTF (CFF cubic) and TTF (TrueType quadratic)
single-glyph fonts for downstream stroke-reconstruction tools (centerline, penstroke).
"""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from svgpathtools import CubicBezier, Line, parse_path


def read_svg_dimensions(svg_path: Path) -> tuple[int, int]:
    root = ET.parse(svg_path).getroot()
    vb = root.attrib.get("viewBox")
    if vb:
        parts = [float(v) for v in vb.replace(",", " ").split()]
        if len(parts) == 4:
            return int(round(parts[2])), int(round(parts[3]))
    w = int(round(float(root.attrib["width"].replace("px", ""))))
    h = int(round(float(root.attrib["height"].replace("px", ""))))
    return w, h


def draw_svg_into_pen(
    svg_path: Path,
    pen,
    height: int,
    scale: float,
    reverse_winding: bool = False,
) -> None:
    def to_font(z: complex) -> tuple[float, float]:
        return (z.real * scale, (height - z.imag) * scale)

    tree = ET.parse(svg_path)
    root = tree.getroot()
    for elem in root.iter():
        if elem.tag.split("}")[-1] != "path":
            continue
        d = elem.attrib.get("d", "")
        path = parse_path(d)
        for sub in path.continuous_subpaths():
            segs = list(sub)
            if not segs:
                continue
            if reverse_winding:
                segs = [s.reversed() for s in reversed(segs)]
            p0 = to_font(segs[0].start)
            pen.moveTo((round(p0[0]), round(p0[1])))
            for s in segs:
                if isinstance(s, Line):
                    pe = to_font(s.end)
                    ps = to_font(s.start)
                    if (round(pe[0]), round(pe[1])) != (round(ps[0]), round(ps[1])):
                        pen.lineTo((round(pe[0]), round(pe[1])))
                elif isinstance(s, CubicBezier):
                    c1 = to_font(s.control1)
                    c2 = to_font(s.control2)
                    pe = to_font(s.end)
                    pen.curveTo(
                        (round(c1[0]), round(c1[1])),
                        (round(c2[0]), round(c2[1])),
                        (round(pe[0]), round(pe[1])),
                    )
            pen.closePath()


def build_fonts(
    src_svg: Path,
    out_dir: Path,
    scale: float = 2.0,
    glyph_name: str = "ampersand",
    codepoint: int = 0x0026,
    font_name: str = "GlyphRef",
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = read_svg_dimensions(src_svg)
    upm = int(round(height * scale))
    adv = int(round(width * scale))

    glyph_order = [".notdef", glyph_name]
    cmap = {codepoint: glyph_name}

    # 1) OTF (CFF cubic)
    fb_otf = FontBuilder(upm, isTTF=False)
    fb_otf.setupGlyphOrder(glyph_order)
    fb_otf.setupCharacterMap(cmap)
    notdef_cs = T2CharStringPen(adv, None).getCharString()
    g_pen = T2CharStringPen(adv, None)
    draw_svg_into_pen(src_svg, g_pen, height=height, scale=scale, reverse_winding=False)
    g_cs = g_pen.getCharString()
    fb_otf.setupCFF(font_name, {"FullName": font_name}, {".notdef": notdef_cs, glyph_name: g_cs}, {})
    fb_otf.setupHorizontalMetrics({".notdef": (adv, 0), glyph_name: (adv, 0)})
    fb_otf.setupHorizontalHeader(ascent=upm, descent=0)
    fb_otf.setupNameTable({"familyName": font_name, "styleName": "Regular"})
    fb_otf.setupOS2(sTypoAscender=upm, sTypoDescender=0, usWinAscent=upm, usWinDescent=0)
    fb_otf.setupPost()
    otf_path = out_dir / "glyph_ref.otf"
    fb_otf.save(str(otf_path))

    # 2) TTF (TrueType quadratic; hmtx LSB must equal glyph xMin so FreeType preserves x alignment)
    fb_ttf = FontBuilder(upm, isTTF=True)
    fb_ttf.setupGlyphOrder(glyph_order)
    fb_ttf.setupCharacterMap(cmap)
    tt_notdef = TTGlyphPen(None).glyph()
    tt_pen = TTGlyphPen(None)
    cu2qu_pen = Cu2QuPen(tt_pen, max_err=0.2, reverse_direction=True)
    draw_svg_into_pen(src_svg, cu2qu_pen, height=height, scale=scale, reverse_winding=False)
    tt_glyph = tt_pen.glyph()
    fb_ttf.setupGlyf({".notdef": tt_notdef, glyph_name: tt_glyph})
    tt_glyph.recalcBounds(fb_ttf.font["glyf"])
    true_lsb = int(tt_glyph.xMin)
    fb_ttf.setupHorizontalMetrics({".notdef": (adv, 0), glyph_name: (adv, true_lsb)})
    fb_ttf.setupHorizontalHeader(ascent=upm, descent=0)
    fb_ttf.setupNameTable({"familyName": font_name, "styleName": "Regular"})
    fb_ttf.setupOS2(sTypoAscender=upm, sTypoDescender=0, usWinAscent=upm, usWinDescent=0)
    fb_ttf.setupPost()
    ttf_path = out_dir / "glyph_ref.ttf"
    fb_ttf.save(str(ttf_path))

    meta = {
        "width_px": width,
        "height_px": height,
        "upm": upm,
        "advance": adv,
        "scale_fu_per_px": scale,
        "glyph_name": glyph_name,
        "codepoint": codepoint,
        "ttf_lsb": true_lsb,
        "otf": otf_path.name,
        "ttf": ttf_path.name,
    }
    (out_dir / "font_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile a single-glyph OTF/TTF from an outline SVG.")
    parser.add_argument("--src-svg", type=Path, required=True, help="Input outline SVG.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for OTF/TTF and font_meta.json.")
    parser.add_argument("--scale", type=float, default=2.0, help="Font units per SVG pixel (default: 2.0).")
    parser.add_argument("--glyph-name", type=str, default="ampersand")
    parser.add_argument("--codepoint", type=lambda s: int(s, 0), default=0x0026)
    args = parser.parse_args()

    meta = build_fonts(args.src_svg, args.out_dir, scale=args.scale, glyph_name=args.glyph_name, codepoint=args.codepoint)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
