#!/usr/bin/env python3
"""Run Potrace and VTracer outline tracing baselines in exact reference SVG coordinates."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
import vtracer


def normalize_potrace_svg(raw_svg: Path, out_svg: Path, width: int, height: int) -> None:
    """Replace pt width/height attributes with exact unitless pixel dimensions matching viewBox."""
    text = raw_svg.read_text()
    text = re.sub(r'width="[^"]+"', f'width="{width}"', text, count=1)
    text = re.sub(r'height="[^"]+"', f'height="{height}"', text, count=1)
    text = re.sub(r'viewBox="[^"]+"', f'viewBox="0 0 {width} {height}"', text, count=1)
    out_svg.write_text(text)


def normalize_vtracer_svg(raw_svg: Path, out_svg: Path, width: int, height: int) -> None:
    """Ensure explicit viewBox and pure-black foreground paths (dropping any white backdrop)."""
    text = raw_svg.read_text()
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(text)
    for elem in list(root):
        fill = (elem.attrib.get("fill") or "").lower()
        if fill in ("#ffffff", "#fefefe", "#fdfdfd", "white", "rgb(255,255,255)"):
            root.remove(elem)
        else:
            elem.attrib["fill"] = "#000000"
    root.attrib["width"] = str(width)
    root.attrib["height"] = str(height)
    root.attrib["viewBox"] = f"0 0 {width} {height}"
    out_svg.write_text(ET.tostring(root, encoding="unicode"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Potrace and VTracer tracing baselines.")
    parser.add_argument("--workdir", type=Path, required=True, help="Experiment working directory containing ref/.")
    parser.add_argument("--potrace-bin", type=str, default="potrace", help="Potrace executable name or path.")
    args = parser.parse_args()

    ref_gray_pgm = args.workdir / "ref/ref_gray.pgm"
    ref_gray_png = args.workdir / "ref/ref_gray.png"
    out_dir = args.workdir / "candidates/baselines"
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(ref_gray_png) as im:
        width, height = im.size

    records = []
    potrace_runs = [
        ("potrace_default", ["-s", "--flat", "-k", "0.5", "-t", "2", "-a", "1.0", "-O", "0.2"]),
        ("potrace_tight", ["-s", "--flat", "-k", "0.5", "-t", "2", "-a", "1.0", "-O", "0.05"]),
        ("potrace_smooth", ["-s", "--flat", "-k", "0.5", "-t", "4", "-a", "1.2", "-O", "0.5"]),
    ]
    for name, flags in potrace_runs:
        raw = out_dir / f"{name}.raw.svg"
        clean = out_dir / f"{name}.svg"
        cmd = [args.potrace_bin, *flags, "-o", str(raw), str(ref_gray_pgm)]
        subprocess.run(cmd, check=True)
        normalize_potrace_svg(raw, clean, width, height)
        records.append({"name": name, "tool": "potrace", "flags": flags, "svg": str(clean.relative_to(args.workdir))})
        print(f"OK: {name} -> {clean}")

    vtracer_runs = [
        ("vtracer_bw_default", dict(corner_threshold=60, length_threshold=4.0, splice_threshold=45, filter_speckle=4, path_precision=3, binary_threshold=128)),
        ("vtracer_bw_fine", dict(corner_threshold=45, length_threshold=2.0, splice_threshold=30, filter_speckle=2, path_precision=3, binary_threshold=128)),
        ("vtracer_bw_smooth", dict(corner_threshold=75, length_threshold=6.0, splice_threshold=60, filter_speckle=4, path_precision=3, binary_threshold=128)),
    ]
    for name, kwargs in vtracer_runs:
        raw = out_dir / f"{name}.raw.svg"
        clean = out_dir / f"{name}.svg"
        cfg = vtracer.Config.bw()
        for k, v in kwargs.items():
            setattr(cfg, k, v)
        vtracer.convert_file(str(ref_gray_png), str(raw), config=cfg)
        normalize_vtracer_svg(raw, clean, width, height)
        records.append({"name": name, "tool": "vtracer", "kwargs": kwargs, "svg": str(clean.relative_to(args.workdir))})
        print(f"OK: {name} -> {clean}")

    (out_dir / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
