#!/usr/bin/env python3
"""Prepare canonical reference foreground extractions from a user-supplied raster image.

Supports both dark-on-light grayscale/RGB scans (`--mode luma`) and black-on-solid-red
extracts (`--mode red-bg`, recovering continuous subpixel alpha from the Red channel).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def parse_crop(text: str | None) -> tuple[int, int, int, int] | None:
    if not text:
        return None
    parts = [int(v.strip()) for v in text.split(",")]
    if len(parts) != 4:
        raise ValueError(f"Expected x0,y0,x1,y1 for --crop, got: {text}")
    return parts[0], parts[1], parts[2], parts[3]


def parse_rgb(text: str) -> tuple[int, int, int]:
    parts = [int(v.strip()) for v in text.split(",")]
    if len(parts) != 3:
        raise ValueError(f"Expected R,G,B for --bg-rgb, got: {text}")
    return parts[0], parts[1], parts[2]


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract canonical subpixel reference alpha and masks.")
    parser.add_argument("--input", type=Path, required=True, help="Source raster image path.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for reference files.")
    parser.add_argument("--mode", choices=["luma", "red-bg"], default="luma", help="Foreground extraction mode.")
    parser.add_argument("--crop", type=str, default=None, help="Optional crop box x0,y0,x1,y1 in source pixels.")
    parser.add_argument("--pad", type=int, default=0, help="Uniform padding (px) added on all 4 sides.")
    parser.add_argument("--pad-left", type=int, default=0, help="Additional left padding (px).")
    parser.add_argument("--bg-rgb", type=str, default="255,255,255", help="Padding background RGB (e.g. 254,0,0 for red-bg).")
    parser.add_argument("--red-bg-max", type=float, default=254.0, help="Reference background Red intensity for --mode red-bg.")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(args.input).convert("RGB")
    arr = np.asarray(im)

    crop_box = parse_crop(args.crop)
    if crop_box is not None:
        x0, y0, x1, y1 = crop_box
        arr = arr[y0:y1, x0:x1, :]

    bg_rgb = parse_rgb(args.bg_rgb)
    pad = max(0, args.pad)
    pad_left = max(0, args.pad_left)
    h_in, w_in, _ = arr.shape
    h = h_in + 2 * pad
    w = w_in + 2 * pad + pad_left
    canvas = np.empty((h, w, 3), dtype=np.uint8)
    canvas[:, :, :] = bg_rgb
    canvas[pad : pad + h_in, pad + pad_left : pad + pad_left + w_in, :] = arr

    Image.fromarray(canvas, mode="RGB").save(args.out_dir / "ref_rgb.png")

    if args.mode == "red-bg":
        r_chan = canvas[..., 0].astype(np.float64)
        alpha = np.clip((args.red_bg_max - r_chan) / max(args.red_bg_max, 1.0), 0.0, 1.0)
    else:
        luma = (
            0.299 * canvas[..., 0].astype(np.float64)
            + 0.587 * canvas[..., 1].astype(np.float64)
            + 0.114 * canvas[..., 2].astype(np.float64)
        )
        alpha = np.clip((255.0 - luma) / 255.0, 0.0, 1.0)

    np.save(args.out_dir / "ref_alpha.npy", alpha.astype(np.float32))

    gray_u8 = np.clip(np.round((1.0 - alpha) * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(gray_u8, mode="L").save(args.out_dir / "ref_gray.png")
    Image.fromarray(gray_u8, mode="L").save(args.out_dir / "ref_gray.pgm")

    for thr, name in [(0.5, "ref_bin_050"), (0.3, "ref_bin_030"), (0.7, "ref_bin_070")]:
        bin_u8 = np.where(alpha >= thr, 0, 255).astype(np.uint8)
        Image.fromarray(bin_u8, mode="L").save(args.out_dir / f"{name}.png")

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(args.out_dir / "ref_rgba_black.png")

    ys, xs = np.where(alpha >= 0.5)
    bbox = (
        {
            "x_min": int(xs.min()),
            "x_max": int(xs.max()),
            "y_min": int(ys.min()),
            "y_max": int(ys.max()),
            "width": int(xs.max() - xs.min() + 1),
            "height": int(ys.max() - ys.min() + 1),
        }
        if len(xs) > 0
        else None
    )
    meta = {
        "mode": args.mode,
        "crop_in_source": list(crop_box) if crop_box is not None else None,
        "pad_px": pad,
        "pad_left_px": pad_left,
        "bg_rgb": list(bg_rgb),
        "canvas_width": w,
        "canvas_height": h,
        "glyph_bbox_alpha_ge_05": bbox,
        "fg_area_alpha_sum": float(alpha.sum()),
        "fg_area_thr_050": int((alpha >= 0.5).sum()),
        "fg_area_thr_030": int((alpha >= 0.3).sum()),
        "fg_area_thr_070": int((alpha >= 0.7).sum()),
        "aa_band_pixels_01_09": int(((alpha > 0.1) & (alpha < 0.9)).sum()),
    }
    (args.out_dir / "ref_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
