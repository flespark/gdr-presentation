#!/usr/bin/env python3
"""
Offline PNG whitespace & overflow scanner for exported Slidev PNGs.

Scans `dist/slides-png/*.png` using Pillow (zero network/port/OCR dependencies):
  - Automatically ignores the faint monochrome bottom-right GDR watermark (~6% opacity)
    by measuring RGB distance from the canvas background (#FAFAF7).
  - Detects content touching/clipped at the bottom or right edge (OVERFLOW / TIGHT).
  - Flags content slides with excessive empty bottom whitespace (SPARSE).

Usage:
  uv run scripts/check_slides_png.py
  uv run scripts/check_slides_png.py --dir dist/slides-png --min-fill 0.65
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "dist" / "slides-png"

# Soft-white canvas (#FAFAF7) — watermark opacity is ~6% (max RGB delta <= 16),
# so a threshold of 24 cleanly filters out the watermark while keeping all text/borders.
BG_RGB = (250, 250, 247)
DELTA_THRESHOLD = 24


def natural_slide_key(path: Path) -> tuple[int, str]:
    m = re.search(r"(\d+)", path.stem)
    return (int(m.group(1)) if m else 9999, path.name)


def scan_png(
    img_path: Path,
    min_bottom_margin_px: int,
    tight_bottom_margin_px: int,
    min_right_margin_px: int,
    min_fill_ratio: float,
) -> dict:
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        # Downsample 2x for fast pure-Python scan while keeping ~2px accuracy
        scale = 2 if w >= 1200 else 1
        sw, sh = w // scale, h // scale
        small = rgb.resize((sw, sh), Image.Resampling.BILINEAR)
        pixels = small.load()

    # Sample top-left & top-right corners to detect non-standard / full-bleed dark slides
    corners = [pixels[2, 2], pixels[sw - 3, 2], pixels[2, sh - 3]]
    bg_r = sum(c[0] for c in corners) // 3
    bg_g = sum(c[1] for c in corners) // 3
    bg_b = sum(c[2] for c in corners) // 3

    min_x, min_y = sw, sh
    max_x, max_y = -1, -1

    for y in range(sh):
        for x in range(sw):
            r, g, b = pixels[x, y]
            if (
                abs(r - bg_r) > DELTA_THRESHOLD
                or abs(g - bg_g) > DELTA_THRESHOLD
                or abs(b - bg_b) > DELTA_THRESHOLD
            ):
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y

    if max_x < 0:
        return {
            "name": img_path.name,
            "size": f"{w}x{h}",
            "status": "SKIP",
            "fill_pct": 0.0,
            "bottom_margin_px": h,
            "right_margin_px": w,
            "notes": ["blank or uniform canvas"],
        }

    # Convert back to original image pixels
    top_px = min_y * scale
    bottom_px = min(h, (max_y + 1) * scale)
    left_px = min_x * scale
    right_px = min(w, (max_x + 1) * scale)

    bottom_margin = h - bottom_px
    right_margin = w - right_px
    fill_ratio = bottom_px / h
    top_ratio = top_px / h

    # Heuristic: vertically centered title/section slides start well below 22% height
    is_centered_slide = top_ratio > 0.22 and (h - bottom_px) / h > 0.20

    errors: list[str] = []
    warnings: list[str] = []

    if bottom_margin < min_bottom_margin_px:
        errors.append(f"OVERFLOW bottom_margin={bottom_margin}px (<{min_bottom_margin_px}px)")
    elif bottom_margin < tight_bottom_margin_px:
        warnings.append(f"TIGHT bottom_margin={bottom_margin}px (<{tight_bottom_margin_px}px)")

    if right_margin < min_right_margin_px:
        errors.append(f"OVERFLOW right_margin={right_margin}px (<{min_right_margin_px}px)")

    if not is_centered_slide and fill_ratio < min_fill_ratio:
        warnings.append(f"SPARSE bottom fill={fill_ratio * 100:.1f}% (<{min_fill_ratio * 100:.0f}%)")

    status = "FAIL" if errors else ("WARN" if warnings else "OK  ")
    return {
        "name": img_path.name,
        "size": f"{w}x{h}",
        "status": status,
        "fill_pct": round(fill_ratio * 100, 1),
        "bottom_margin_px": bottom_margin,
        "right_margin_px": right_margin,
        "left_px": left_px,
        "top_px": top_px,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline PNG whitespace & overflow scanner for Slidev exports")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR, help="Directory containing exported slide PNGs")
    parser.add_argument("--min-bottom-margin", type=int, default=24, help="Fail if bottom margin < N px (on ~1080p)")
    parser.add_argument("--tight-bottom-margin", type=int, default=56, help="Warn if bottom margin < N px")
    parser.add_argument("--min-right-margin", type=int, default=20, help="Fail if right margin < N px")
    parser.add_argument("--min-fill", type=float, default=0.68, help="Warn if content bottom fill ratio < value")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    args = parser.parse_args()

    if not args.dir.exists():
        print(f"Directory not found: {args.dir}\nRun `pnpm export:png` first.", file=sys.stderr)
        return 2

    pngs = sorted(args.dir.glob("*.png"), key=natural_slide_key)
    if not pngs:
        print(f"No PNG files found in {args.dir}", file=sys.stderr)
        return 2

    print(f"Scanning {len(pngs)} exported slide PNGs in {args.dir}...\n")
    total_errors = 0
    total_warnings = 0

    for png in pngs:
        res = scan_png(
            png,
            min_bottom_margin_px=args.min_bottom_margin,
            tight_bottom_margin_px=args.tight_bottom_margin,
            min_right_margin_px=args.min_right_margin,
            min_fill_ratio=args.min_fill,
        )
        errs = res.get("errors", [])
        warns = res.get("warnings", [])
        total_errors += len(errs)
        total_warnings += len(warns)
        notes = " | ".join(errs + warns)
        print(
            f"  {res['name']:>6s}  [{res['status']}]  fill={res['fill_pct']:5.1f}%  "
            f"bottom_margin={res['bottom_margin_px']:4d}px  right_margin={res['right_margin_px']:4d}px"
            + (f"  -> {notes}" if notes else "")
        )

    print(f"\nSummary: {total_errors} error(s), {total_warnings} warning(s).")
    if total_errors > 0 or (args.strict and total_warnings > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
