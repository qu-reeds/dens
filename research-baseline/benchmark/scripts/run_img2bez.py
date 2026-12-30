#!/usr/bin/env python3
"""Run img2bez parameter sweep and retain SVG, GLIF, JSON, and UFO outlines."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from PIL import Image


def json_outline_to_svg_path(
    glyph_json: dict,
    dx: float,
    font_scale: float,
    y_offset: float,
    height: int,
) -> str:
    """Invert img2bez::place() algebraically back into reference pixel coordinates:
      x_px = (x_font - dx) / font_scale
      y_px = H - (y_font - y_offset) / font_scale
    """
    def tx(x: float, y: float) -> tuple[float, float]:
        return ((x - dx) / font_scale, height - (y - y_offset) / font_scale)

    parts = []
    for contour in glyph_json["outline"]["contours"]:
        pts = contour["points"]
        if not pts:
            continue
        on_idx = next((i for i, p in enumerate(pts) if p.get("type") in ("line", "curve", "move")), None)
        if on_idx is None:
            continue
        ordered = pts[on_idx:] + pts[:on_idx]
        x0, y0 = tx(ordered[0]["x"], ordered[0]["y"])
        parts.append(f"M{x0:.4f} {y0:.4f}")
        i = 1
        n = len(ordered)
        while i <= n:
            p = ordered[i % n]
            ptype = p.get("type")
            if ptype == "line":
                x, y = tx(p["x"], p["y"])
                parts.append(f"L{x:.4f} {y:.4f}")
                i += 1
            elif ptype is None:
                c1 = p
                c2 = ordered[(i + 1) % n]
                ep = ordered[(i + 2) % n]
                if ep.get("type") != "curve":
                    raise ValueError(f"Unexpected point sequence: {c1}, {c2}, {ep}")
                x1, y1 = tx(c1["x"], c1["y"])
                x2, y2 = tx(c2["x"], c2["y"])
                xe, ye = tx(ep["x"], ep["y"])
                parts.append(f"C{x1:.4f} {y1:.4f} {x2:.4f} {y2:.4f} {xe:.4f} {ye:.4f}")
                i += 3
            elif ptype == "curve":
                x, y = tx(p["x"], p["y"])
                parts.append(f"L{x:.4f} {y:.4f}")
                i += 1
            else:
                i += 1
        parts.append("Z")
    return " ".join(parts)


def run_one(
    img2bez_bin: str,
    ref_gray: Path,
    out_dir: Path,
    workdir: Path,
    width: int,
    height: int,
    name: str,
    extra_args: list[str],
    target_height: float,
    y_offset: float,
    glyph_name: str,
    unicode_hex: str,
) -> dict:
    run_dir = out_dir / name
    run_dir.mkdir(parents=True, exist_ok=True)
    json_path = run_dir / f"{name}.json"
    glif_path = run_dir / f"{name}.glif"
    ufo_path = run_dir / f"{name}.ufo"

    base_args = [
        img2bez_bin,
        "-i", str(ref_gray),
        "-n", glyph_name,
        "-u", unicode_hex,
        "--target-height", str(target_height),
        "--y-offset", str(y_offset),
        *extra_args,
    ]

    cmd_json = [*base_args, "-o", str(json_path), "--format", "json"]
    proc = subprocess.run(cmd_json, capture_output=True, text=True, check=True)
    stderr = proc.stderr

    m_dx = re.search(r"Render\s+dx=([+-]?[0-9.]+)\s+dy=([+-]?[0-9.]+)", stderr)
    if not m_dx:
        raise RuntimeError(f"Could not parse dx from img2bez stderr:\n{stderr}")
    dx = float(m_dx.group(1))
    font_scale = target_height / float(height)

    subprocess.run([*base_args, "-o", str(glif_path), "--format", "glif"], capture_output=True, text=True, check=True)
    subprocess.run([*base_args, "-o", str(ufo_path), "--format", "ufo"], capture_output=True, text=True, check=True)

    glyph_data = json.loads(json_path.read_text())
    d_str = json_outline_to_svg_path(glyph_data, dx, font_scale, y_offset, height)
    svg_path = out_dir / f"{name}.svg"
    svg_path.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <path d="{d_str}" fill="#000000" fill-rule="nonzero"/>\n'
        f'</svg>\n'
    )

    n_contours = len(glyph_data["outline"]["contours"])
    n_on = sum(1 for c in glyph_data["outline"]["contours"] for p in c["points"] if p.get("type") is not None)
    n_off = sum(1 for c in glyph_data["outline"]["contours"] for p in c["points"] if p.get("type") is None)
    n_smooth = sum(1 for c in glyph_data["outline"]["contours"] for p in c["points"] if p.get("smooth"))

    print(f"OK {name}: contours={n_contours} on={n_on} off={n_off} smooth={n_smooth} dx={dx:.2f} scale={font_scale:.4f}")
    return {
        "name": name,
        "extra_args": extra_args,
        "target_height": target_height,
        "dx": dx,
        "font_scale": font_scale,
        "y_offset": y_offset,
        "svg": str(svg_path.relative_to(workdir)),
        "json": str(json_path.relative_to(workdir)),
        "glif": str(glif_path.relative_to(workdir)),
        "ufo": str(ufo_path.relative_to(workdir)),
        "contours": n_contours,
        "on_curve": n_on,
        "off_curve": n_off,
        "smooth_points": n_smooth,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run img2bez parameter sweep.")
    parser.add_argument("--workdir", type=Path, required=True, help="Experiment working directory containing ref/.")
    parser.add_argument("--img2bez-bin", type=str, default="img2bez", help="Path to compiled img2bez binary.")
    parser.add_argument("--glyph-name", type=str, default="ampersand")
    parser.add_argument("--unicode-hex", type=str, default="0026")
    args = parser.parse_args()

    ref_gray = args.workdir / "ref/ref_gray.png"
    out_dir = args.workdir / "candidates/img2bez"
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(ref_gray) as im:
        width, height = im.size

    configs = [
        ("img2bez_clean_nogrid", ["--profile", "clean", "--grid", "0"], height, 0),
        ("img2bez_clean_acc05", ["--profile", "clean", "--accuracy", "0.5", "--grid", "0"], height, 0),
        ("img2bez_clean_acc20", ["--profile", "clean", "--accuracy", "2.0", "--grid", "0"], height, 0),
        ("img2bez_clean_grid2_sg8", ["--profile", "clean", "--grid", "2", "--structure-grid", "8"], 1024, 0),
        ("img2bez_clean_acc05_g2_sg0", ["--profile", "clean", "--accuracy", "0.9", "--grid", "2", "--structure-grid", "0"], 1024, 0),
        ("img2bez_clean_acc05_g2_sg8", ["--profile", "clean", "--accuracy", "0.9", "--grid", "2", "--structure-grid", "8"], 1024, 0),
        ("img2bez_clean_smooth_g2", ["--profile", "clean", "--mode", "smooth-g2", "--grid", "0"], height, 0),
        ("img2bez_photo_nogrid", ["--profile", "photo", "--grid", "0"], height, 0),
    ]
    records = [
        run_one(
            args.img2bez_bin,
            ref_gray,
            out_dir,
            args.workdir,
            width,
            height,
            name,
            extra,
            th,
            yo,
            args.glyph_name,
            args.unicode_hex,
        )
        for name, extra, th, yo in configs
    ]
    (out_dir / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
