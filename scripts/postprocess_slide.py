#!/usr/bin/env python3
"""Post-process Banana-generated 16:9 slide diagrams for Slidev.

Standardizes resolution (1920x1080 with optional gentle sharpening on
downsampling), optionally re-renders OCR-detected text regions using crisp
local system TrueType/OpenType fonts (`--retype-fonts`), composites the exact
monochrome GDR pocket-watch watermark in the bottom-right corner (matching
Slidev's CSS `.slidev-layout::after` crop and opacity), and optionally enforces
PaddleOCR required/forbidden token checks.

Usage (managed via `pyproject.toml` + `uv`):
  uv run scripts/postprocess_slide.py --all
  uv run scripts/postprocess_slide.py assets/slides-raw/backtrace-fail-closed.png --retype-fonts
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = REPO_ROOT / "assets" / "slides-raw"
DEFAULT_OUT_DIR = REPO_ROOT / "public" / "images" / "slides"
DEFAULT_WATERMARK = REPO_ROOT / "public" / "images" / "gdr-icon.png"

# Target 16:9 canvas & uniform bottom-right watermark geometry (matches style.css)
TARGET_WIDTH = 1920
TARGET_HEIGHT = 1080
WATERMARK_SIZE = 430          # ~220px at 980px Slidev viewport -> ~430px at 1920px
WATERMARK_OFFSET_X = -102     # identical half-cropped corner overhang
WATERMARK_OFFSET_Y = -102
WATERMARK_OPACITY = 0.065     # subtle monochrome watermark

# Candidate system CJK + Latin sans-serif fonts for `--retype-fonts`
DEFAULT_FONT_CANDIDATES = (
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Medium.ttc",
    "C:/Windows/Fonts/msyh.ttc",
)


def find_system_font(explicit_font: Path | None = None) -> Path | None:
    """Resolve a crisp local CJK + Latin font file for true-font retyping."""
    if explicit_font:
        if explicit_font.exists():
            return explicit_font
        print(f"[warn] Requested font not found: {explicit_font}", file=sys.stderr)
        return None
    for candidate in DEFAULT_FONT_CANDIDATES:
        p = Path(candidate)
        if p.exists():
            return p
    return None


def _sample_border_bg_color(img: Image.Image, box: tuple[int, int, int, int]) -> tuple[int, int, int]:
    """Sample median RGB along a 2px ring outside a text bbox to match solid box fills."""
    w, h = img.size
    x1, y1, x2, y2 = box
    pixels: list[tuple[int, int, int]] = []
    rgb = img.convert("RGB")

    top_y = max(0, y1 - 2)
    bot_y = min(h - 1, y2 + 2)
    left_x = max(0, x1 - 2)
    right_x = min(w - 1, x2 + 2)

    for x in range(left_x, right_x + 1, max(1, (right_x - left_x) // 16)):
        pixels.append(rgb.getpixel((x, top_y)))
        pixels.append(rgb.getpixel((x, bot_y)))
    for y in range(top_y, bot_y + 1, max(1, (bot_y - top_y) // 8)):
        pixels.append(rgb.getpixel((left_x, y)))
        pixels.append(rgb.getpixel((right_x, y)))

    if not pixels:
        return (255, 255, 255)
    return (
        int(statistics.median(p[0] for p in pixels)),
        int(statistics.median(p[1] for p in pixels)),
        int(statistics.median(p[2] for p in pixels)),
    )


def _sample_ink_color(
    img: Image.Image,
    box: tuple[int, int, int, int],
    bg: tuple[int, int, int],
) -> tuple[int, int, int]:
    """Estimate original text ink color by picking pixels furthest from the box background."""
    x1, y1, x2, y2 = box
    crop = img.convert("RGB").crop((x1, y1, x2, y2))
    raw_pixels = list(crop.getdata())
    if not raw_pixels:
        return (30, 41, 59)

    scored = sorted(
        raw_pixels,
        key=lambda p: abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]),
        reverse=True,
    )
    top_n = scored[: max(8, len(scored) // 12)]
    return (
        int(statistics.median(p[0] for p in top_n)),
        int(statistics.median(p[1] for p in top_n)),
        int(statistics.median(p[2] for p in top_n)),
    )


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: Path,
    max_w: int,
    max_h: int,
) -> ImageFont.FreeTypeFont:
    """Find the largest FreeType font size that fits cleanly inside (max_w, max_h)."""
    size = max(12, int(max_h * 0.88))
    while size > 10:
        font = ImageFont.truetype(str(font_path), size=size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= max_w * 1.04 and th <= max_h * 1.05:
            return font
        size -= 1
    return ImageFont.truetype(str(font_path), size=10)


def retype_text_with_system_fonts(
    image: Image.Image,
    font_path: Path | None = None,
    min_confidence: float = 0.78,
) -> Image.Image:
    """Erase AI-rendered text bboxes with solid local fill and redraw crisp system fonts.

    Requires optional `ocr` dependency group (`uv sync --extra ocr`).
    """
    try:
        import numpy as np  # type: ignore
        from paddleocr import PaddleOCR  # type: ignore
    except ImportError:
        print(
            "[warn] --retype-fonts requires optional OCR dependencies; "
            "run `uv sync --extra ocr` first. Skipping font retyping.",
            file=sys.stderr,
        )
        return image

    resolved_font = find_system_font(font_path)
    if not resolved_font:
        print(
            "[warn] No CJK system font found; pass `--font /path/to/font.ttf`. "
            "Skipping font retyping.",
            file=sys.stderr,
        )
        return image

    ocr = PaddleOCR(use_angle_cls=False, lang="ch", show_log=False)
    rgb_img = image.convert("RGB")
    result: Any = ocr.ocr(np.array(rgb_img), cls=False)
    entries = [entry for page in (result or []) for entry in (page or [])]
    if not entries:
        return image

    out = rgb_img.copy()
    draw = ImageDraw.Draw(out)
    w, h = out.size
    retyped = 0

    for quad, (text, conf) in entries:
        text = str(text).strip()
        if not text or float(conf) < min_confidence:
            continue
        xs = [int(round(pt[0])) for pt in quad]
        ys = [int(round(pt[1])) for pt in quad]
        x1, y1 = max(0, min(xs)), max(0, min(ys))
        x2, y2 = min(w - 1, max(xs)), min(h - 1, max(ys))
        bw, bh = x2 - x1, y2 - y1
        if bw < 10 or bh < 10:
            continue

        bg = _sample_border_bg_color(rgb_img, (x1, y1, x2, y2))
        ink = _sample_ink_color(rgb_img, (x1, y1, x2, y2), bg)

        # Erase original AI-rendered text cleanly using sampled box fill
        pad = 2
        draw.rectangle(
            [max(0, x1 - pad), max(0, y1 - pad), min(w - 1, x2 + pad), min(h - 1, y2 + pad)],
            fill=bg,
        )

        # Re-render crisp system font centered inside original bbox
        font = _fit_font(draw, text, resolved_font, bw, bh)
        tb = draw.textbbox((0, 0), text, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx = x1 + (bw - tw) / 2 - tb[0]
        ty = y1 + (bh - th) / 2 - tb[1]
        draw.text((tx, ty), text, fill=ink, font=font)
        retyped += 1

    print(f"[retype] Re-rendered {retyped} text regions with {resolved_font.name}.")
    return out.convert("RGBA")


def build_monochrome_watermark(icon_path: Path, size: int, opacity: float) -> Image.Image:
    """Load the GDR icon and convert it into a subtle cool-gray RGBA watermark."""
    icon = Image.open(icon_path).convert("RGBA")
    icon = icon.resize((size, size), Image.Resampling.LANCZOS)

    r, g, b, alpha = icon.split()
    gray = ImageOps.grayscale(Image.merge("RGB", (r, g, b)))
    gray = ImageEnhance.Contrast(gray).enhance(1.08)
    gray = ImageEnhance.Brightness(gray).enhance(1.05)

    # Slight cool-slate tint so it harmonizes with #FAFAF7 light whiteboard slides
    tinted = ImageOps.colorize(gray, black="#475569", white="#cbd5e1").convert("RGB")
    tr, tg, tb = tinted.split()
    scaled_alpha = alpha.point(lambda a: int(a * opacity))
    return Image.merge("RGBA", (tr, tg, tb, scaled_alpha))


def process_slide(
    src_path: Path,
    dst_path: Path,
    watermark_path: Path = DEFAULT_WATERMARK,
    retype_fonts: bool = False,
    font_path: Path | None = None,
    sharpen: bool = True,
) -> Path:
    """Normalize a 16:9 raw slide image, optionally retype text, and composite watermark."""
    base = Image.open(src_path).convert("RGBA")
    was_downsampled = base.width > TARGET_WIDTH

    if base.size != (TARGET_WIDTH, TARGET_HEIGHT):
        base = ImageOps.fit(
            base,
            (TARGET_WIDTH, TARGET_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )

    if retype_fonts:
        base = retype_text_with_system_fonts(base, font_path=font_path)
    elif sharpen and was_downsampled:
        # Gentle unsharp mask after 2K/4K -> 1080p downsampling for crisp strokes
        base = base.convert("RGB").filter(
            ImageFilter.UnsharpMask(radius=1.0, percent=65, threshold=3)
        ).convert("RGBA")

    wm = build_monochrome_watermark(watermark_path, WATERMARK_SIZE, WATERMARK_OPACITY)
    paste_x = TARGET_WIDTH - WATERMARK_SIZE - WATERMARK_OFFSET_X
    paste_y = TARGET_HEIGHT - WATERMARK_SIZE - WATERMARK_OFFSET_Y

    overlay = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 0))
    overlay.paste(wm, (paste_x, paste_y), wm)
    composed = Image.alpha_composite(base, overlay).convert("RGB")

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    composed.save(dst_path, format="PNG", optimize=True)
    return dst_path


def run_ocr_check(image_path: Path, required: list[str], forbidden: list[str]) -> bool:
    """Optional PaddleOCR token gate (requires `uv sync --extra ocr`)."""
    try:
        from paddleocr import PaddleOCR  # type: ignore
    except ImportError:
        print(
            "[warn] paddleocr is not installed; skipping OCR check "
            "(install via `uv sync --extra ocr`).",
            file=sys.stderr,
        )
        return True

    ocr = PaddleOCR(use_angle_cls=False, lang="ch", show_log=False)
    result = ocr.ocr(str(image_path), cls=False)
    lines = [entry[1][0] for page in (result or []) for entry in (page or [])]
    joined = "\n".join(lines)

    ok = True
    for token in required:
        if token.lower() not in joined.lower():
            print(f"[FAIL] Missing required token in {image_path.name}: {token}", file=sys.stderr)
            ok = False
    for token in forbidden:
        if token.lower() in joined.lower():
            print(f"[FAIL] Found forbidden token in {image_path.name}: {token}", file=sys.stderr)
            ok = False
    if ok:
        print(f"[PASS] OCR gate passed for {image_path.name} ({len(lines)} text boxes detected).")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Post-process Banana slide images with uniform GDR watermark and optional true-font retyping."
    )
    parser.add_argument("input", nargs="?", type=Path, help="Input raw image path")
    parser.add_argument("-o", "--output", type=Path, help="Output PNG path")
    parser.add_argument("--all", action="store_true", help="Batch-process all images in assets/slides-raw/")
    parser.add_argument("--watermark", type=Path, default=DEFAULT_WATERMARK, help="GDR icon path")
    parser.add_argument(
        "--retype-fonts",
        action="store_true",
        help="Optional: use PaddleOCR + local system TrueType font to re-render crisp text",
    )
    parser.add_argument("--font", type=Path, help="Custom TTF/TTC font path for --retype-fonts")
    parser.add_argument("--no-sharpen", action="store_true", help="Disable gentle downsampling sharpening")
    parser.add_argument("--require", action="append", default=[], help="Required text token (OCR check)")
    parser.add_argument("--forbid", action="append", default=[], help="Forbidden text token (OCR check)")
    args = parser.parse_args()

    if not args.watermark.exists():
        print(f"[error] Watermark icon not found: {args.watermark}", file=sys.stderr)
        return 1

    targets: list[tuple[Path, Path]] = []
    if args.all:
        if not DEFAULT_RAW_DIR.exists():
            print(f"[error] Raw slide directory not found: {DEFAULT_RAW_DIR}", file=sys.stderr)
            return 1
        for src in sorted(DEFAULT_RAW_DIR.iterdir()):
            if src.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                targets.append((src, DEFAULT_OUT_DIR / f"{src.stem}.png"))
    elif args.input:
        out = args.output or (DEFAULT_OUT_DIR / f"{args.input.stem}.png")
        targets.append((args.input, out))
    else:
        parser.print_help()
        return 2

    all_ok = True
    for src, dst in targets:
        out_path = process_slide(
            src,
            dst,
            watermark_path=args.watermark,
            retype_fonts=args.retype_fonts,
            font_path=args.font,
            sharpen=not args.no_sharpen,
        )
        print(f"[ok] {src} -> {out_path}")
        if args.require or args.forbid:
            if not run_ocr_check(out_path, args.require, args.forbid):
                all_ok = False

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
