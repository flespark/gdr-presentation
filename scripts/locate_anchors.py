#!/usr/bin/env python3
"""Locate interactive (?) overlay anchors on rendered hero diagram slides via PaddleOCR.

Reads declarative `anchors:` entries from `assets/slide-prompts.yaml`, runs PaddleOCR
on `public/images/slides/<slide_id>.png` (1920x1080), detects either:
  - `box-top-right`: ray-casts upward and rightward from the matched OCR text bbox to
    find the enclosing dark-slate card border, then snaps the anchor cleanly inside the
    card's top-right corner.
  - `token-right`: places the anchor cleanly to the right of an inline OCR text token,
    nudging automatically if another OCR text bbox lies immediately adjacent.

Exports percentage coordinates (0..100, center-anchored with `translate(-50%, -50%)`)
into `data/slide-anchors.json` so Slidev Vue components consume them directly without
manual CSS tweaking.

With `--verify`, also renders a debug overlay PNG to `dist/anchor-debug/<id>-anchors.png`
and asserts geometric invariants (all matched, in-bounds, border detected, zero overlap
with any OCR text bbox).

Usage:
    uv run --extra ocr scripts/locate_anchors.py --id tdd-ci-architecture --verify
    uv run --extra ocr scripts/locate_anchors.py --all --verify
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PROMPTS_YAML = ROOT / "assets" / "slide-prompts.yaml"
SLIDES_DIR = ROOT / "public" / "images" / "slides"
RAW_DIR = ROOT / "assets" / "slides-raw"
ANCHORS_JSON = ROOT / "data" / "slide-anchors.json"
DEBUG_DIR = ROOT / ".cache" / "anchor-debug"

# Card border luminance threshold (matches dark-slate, emerald, blue, and warm amber single-line strokes; soft fills are >220)
BORDER_LUMA_THRESHOLD = 165
# Approximate rendered (?) button diameter on a 1920x1080 canvas (~17px on 980px Slidev = ~33px on 1920px)
BUTTON_DIAMETER_PX = 32


@dataclass
class OcrBox:
    text: str
    score: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2.0

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2.0


def normalize_text(text: str) -> str:
    """Normalize whitespace and common punctuation for resilient OCR matching."""
    t = text.strip().lower()
    t = re.sub(r"[\s·•\-_—:：()（）\[\]【】]", "", t)
    return t


def run_paddle_ocr(img_path: Path) -> list[OcrBox]:
    """Run PaddleOCR and return normalized OcrBox entries (supports v2 and v3 APIs)."""
    local_paddle = ROOT / ".cache" / "paddleocr"
    if local_paddle.is_dir():
        import os

        cache_home = ROOT / ".cache" / "home"
        cache_home.mkdir(parents=True, exist_ok=True)
        link_path = cache_home / ".paddleocr"
        if not link_path.exists():
            link_path.symlink_to(local_paddle)
        os.environ["HOME"] = str(cache_home)

    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:
        raise RuntimeError(
            "PaddleOCR is not installed. Sync the ocr extra first:\n"
            "  uv sync --extra ocr\n"
            "or run via:\n"
            "  uv run --extra ocr scripts/locate_anchors.py --id <slide-id> --verify"
        ) from exc

    ocr = PaddleOCR(use_angle_cls=False, lang="ch", show_log=False)
    boxes: list[OcrBox] = []

    if hasattr(ocr, "ocr"):
        raw = ocr.ocr(str(img_path), cls=False)
        lines = raw[0] if raw and isinstance(raw, list) and raw[0] else []
        for item in lines:
            if not item or len(item) < 2:
                continue
            pts, rec = item[0], item[1]
            text = str(rec[0]) if isinstance(rec, (list, tuple)) else str(rec)
            score = float(rec[1]) if isinstance(rec, (list, tuple)) and len(rec) > 1 else 1.0
            xs = [float(p[0]) for p in pts]
            ys = [float(p[1]) for p in pts]
            boxes.append(OcrBox(text=text, score=score, x1=min(xs), y1=min(ys), x2=max(xs), y2=max(ys)))
    else:
        # PaddleOCR 3.x fallback
        results = ocr.predict(str(img_path))
        for res in results or []:
            polys = res.get("dt_polys", []) if isinstance(res, dict) else getattr(res, "dt_polys", [])
            texts = res.get("rec_texts", []) if isinstance(res, dict) else getattr(res, "rec_texts", [])
            scores = res.get("rec_scores", []) if isinstance(res, dict) else getattr(res, "rec_scores", [])
            for pts, text, score in zip(polys, texts, scores):
                xs = [float(p[0]) for p in pts]
                ys = [float(p[1]) for p in pts]
                boxes.append(OcrBox(text=str(text), score=float(score), x1=min(xs), y1=min(ys), x2=max(xs), y2=max(ys)))

    return boxes


def match_ocr_box(boxes: list[OcrBox], query: str) -> OcrBox | None:
    """Find the best OCR box matching `query` (exact normalized -> substring -> token overlap)."""
    q_norm = normalize_text(query)
    if not q_norm:
        return None

    best: tuple[float, OcrBox] | None = None
    for box in boxes:
        t_norm = normalize_text(box.text)
        if not t_norm:
            continue
        if t_norm == q_norm:
            rank = 3.0 + box.score
        elif q_norm in t_norm:
            # Prefer tighter match (shorter extra text)
            coverage = len(q_norm) / max(len(t_norm), 1)
            rank = 2.0 + coverage + 0.2 * box.score
        elif t_norm in q_norm and len(t_norm) >= 3:
            coverage = len(t_norm) / max(len(q_norm), 1)
            rank = 1.0 + coverage + 0.2 * box.score
        else:
            # Character overlap fallback for slight OCR typos
            common = sum(1 for ch in set(q_norm) if ch in t_norm)
            ratio = common / max(len(set(q_norm)), 1)
            if ratio < 0.72:
                continue
            rank = ratio + 0.1 * box.score

        if best is None or rank > best[0]:
            best = (rank, box)

    return best[1] if best else None


def find_enclosing_top_right(
    gray: Image.Image,
    box: OcrBox,
    max_up_px: int = 150,
    max_right_px: int = 420,
) -> tuple[float | None, float | None]:
    """Ray-cast upward and rightward from OCR text bbox to detect dark single-line card borders."""
    w, h = gray.size
    px = gray.load()

    # 1. Scan upward across the text's horizontal span to find the card's top border.
    x_start = max(0, int(box.x1))
    x_end = min(w - 1, int(box.x2))
    span_w = max(1, x_end - x_start + 1)

    top_y: float | None = None
    y_min = max(0, int(box.y1) - max_up_px)
    for y in range(max(0, int(box.y1) - 4), y_min - 1, -1):
        dark_count = sum(1 for x in range(x_start, x_end + 1) if px[x, y] < BORDER_LUMA_THRESHOLD)
        if dark_count / span_w >= 0.45:
            # Walk up 1-3px to the outer edge of the stroke
            while y > 0 and sum(1 for x in range(x_start, x_end + 1) if px[x, y - 1] < BORDER_LUMA_THRESHOLD) / span_w >= 0.35:
                y -= 1
            top_y = float(y)
            break

    # 2. Scan rightward across a vertical band inside the card to find the card's right border.
    band_top = int(top_y + 12) if top_y is not None else max(0, int(box.y1) - 10)
    band_bot = min(h - 1, int(box.y2) + 52)
    if band_bot <= band_top + 8:
        band_bot = min(h - 1, band_top + 48)
    span_h = max(1, band_bot - band_top + 1)

    right_x: float | None = None
    x_max = min(w - 1, int(box.x2) + max_right_px)
    for x in range(min(w - 1, int(box.x2) + 4), x_max + 1):
        dark_count = sum(1 for y in range(band_top, band_bot + 1) if px[x, y] < BORDER_LUMA_THRESHOLD)
        if dark_count / span_h >= 0.42:
            # Walk right 1-3px to the outer edge of the stroke
            while x + 1 < w and sum(1 for y in range(band_top, band_bot + 1) if px[x + 1, y] < BORDER_LUMA_THRESHOLD) / span_h >= 0.32:
                x += 1
            right_x = float(x)
            break

    return top_y, right_x


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return not (ax2 <= bx1 or bx2 <= ax1 or ay2 <= by1 or by2 <= ay1)


def button_rect(cx: float, cy: float, radius: float = BUTTON_DIAMETER_PX / 2.0) -> tuple[float, float, float, float]:
    return (cx - radius, cy - radius, cx + radius, cy + radius)


def resolve_token_right_collision(
    cx: float,
    cy: float,
    all_boxes: list[OcrBox],
    width: int,
    height: int,
) -> tuple[float, float]:
    """If a `token-right` button overlaps adjacent OCR text, nudge right past it cleanly."""
    rad = BUTTON_DIAMETER_PX / 2.0
    for _ in range(6):
        brect = button_rect(cx, cy, rad)
        collider = next(
            (b for b in all_boxes if rects_overlap(brect, (b.x1 - 2, b.y1 - 2, b.x2 + 2, b.y2 + 2))),
            None,
        )
        if collider is None:
            return cx, cy
        # Nudge right past the colliding OCR token
        cx = min(width - rad - 4, collider.x2 + rad + 8)
    return cx, min(height - rad - 4, max(rad + 4, cy))


def locate_slide_anchors(
    slide_cfg: dict[str, Any],
    img_path: Path,
    verify: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Locate all declared anchors on one slide and optionally run geometric verification."""
    slide_id = slide_cfg["id"]
    anchor_specs = slide_cfg.get("anchors") or []
    if not anchor_specs:
        return {}, []

    img = Image.open(img_path).convert("RGB")
    w, h = img.size
    gray = img.convert("L")
    ocr_boxes = run_paddle_ocr(img_path)

    results: dict[str, Any] = {}
    errors: list[str] = []

    debug_img = img.copy() if verify else None
    draw = ImageDraw.Draw(debug_img) if debug_img else None
    if draw:
        for b in ocr_boxes:
            draw.rectangle([b.x1, b.y1, b.x2, b.y2], outline=(147, 197, 253), width=1)

    for spec in anchor_specs:
        aid = spec["id"]
        query = spec["query"]
        mode = spec.get("mode", "box-top-right")
        matched = match_ocr_box(ocr_boxes, query)

        if matched is None:
            errors.append(f"[{slide_id}:{aid}] OCR query not found: {query!r}")
            continue

        border_top: float | None = None
        border_right: float | None = None
        border_detected = False

        if mode == "box-top-right":
            inset_x, inset_y = spec.get("inset_px", [14, 14])
            # Scale inset proportionally if image isn't 1920x1080
            scale_x = w / 1920.0
            scale_y = h / 1080.0
            border_top, border_right = find_enclosing_top_right(gray, matched)
            border_detected = border_top is not None and border_right is not None
            corner_x = border_right if border_right is not None else min(w - 20.0, matched.x2 + 64.0 * scale_x)
            corner_y = border_top if border_top is not None else max(20.0, matched.y1 - 14.0 * scale_y)
            cx = corner_x - inset_x * scale_x
            cy = corner_y + inset_y * scale_y
            if not border_detected:
                errors.append(
                    f"[{slide_id}:{aid}] border ray-cast incomplete "
                    f"(top={border_top}, right={border_right}) for {query!r}"
                )
        elif mode == "token-right":
            off_x, off_y = spec.get("offset_px", [14, 0])
            scale_x = w / 1920.0
            scale_y = h / 1080.0
            cx = matched.x2 + off_x * scale_x + (BUTTON_DIAMETER_PX / 2.0) * scale_x
            cy = matched.cy + off_y * scale_y
            cx, cy = resolve_token_right_collision(cx, cy, ocr_boxes, w, h)
        else:
            errors.append(f"[{slide_id}:{aid}] unsupported mode: {mode!r}")
            continue

        left_pct = round(cx / w * 100.0, 2)
        top_pct = round(cy / h * 100.0, 2)

        # Geometric invariant checks
        if not (2.0 <= left_pct <= 98.0 and 2.0 <= top_pct <= 98.0):
            errors.append(f"[{slide_id}:{aid}] out of safe bounds: ({left_pct}%, {top_pct}%)")

        rad = (BUTTON_DIAMETER_PX / 2.0) * (w / 1920.0)
        brect = button_rect(cx, cy, rad)
        overlapping = [
            b.text
            for b in ocr_boxes
            if rects_overlap(brect, (b.x1, b.y1, b.x2, b.y2))
        ]
        if overlapping:
            errors.append(f"[{slide_id}:{aid}] button overlaps OCR text: {overlapping}")

        results[aid] = {
            "left": left_pct,
            "top": top_pct,
            "mode": mode,
            "query": query,
            "matched_text": matched.text,
            "confidence": round(matched.score, 3),
            "border_detected": border_detected if mode == "box-top-right" else None,
            "ocr_box_px": [round(matched.x1, 1), round(matched.y1, 1), round(matched.x2, 1), round(matched.y2, 1)],
        }

        if draw:
            draw.rectangle([matched.x1, matched.y1, matched.x2, matched.y2], outline=(37, 99, 235), width=3)
            if border_top is not None:
                draw.line([(matched.x1 - 20, border_top), (border_right or matched.x2 + 60, border_top)], fill=(5, 150, 105), width=2)
            if border_right is not None:
                draw.line([(border_right, border_top or matched.y1 - 20), (border_right, matched.y2 + 40)], fill=(5, 150, 105), width=2)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(225, 29, 72), width=4)
            draw.text((cx + rad + 6, cy - 10), f"{aid} ({left_pct}%, {top_pct}%)", fill=(225, 29, 72))

    if verify and debug_img is not None:
        DEBUG_DIR.mkdir(parents=True, exist_ok=True)
        out_png = DEBUG_DIR / f"{slide_id}-anchors.png"
        debug_img.save(out_png)
        print(f"  [debug] saved overlay -> {out_png.relative_to(ROOT)}")

    return results, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Locate (?) anchor coordinates on hero slides via PaddleOCR.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--id", help="Slide ID from assets/slide-prompts.yaml")
    group.add_argument("--all", action="store_true", help="Locate anchors for all slides declaring `anchors:`")
    parser.add_argument("--raw", action="store_true", help="Read from assets/slides-raw/ instead of public/images/slides/")
    parser.add_argument("--verify", action="store_true", help="Save debug overlay PNG and enforce geometric checks")
    args = parser.parse_args()

    cfg = yaml.safe_load(PROMPTS_YAML.read_text(encoding="utf-8"))
    slides = cfg.get("slides", [])
    if args.id:
        targets = [s for s in slides if s["id"] == args.id]
        if not targets:
            print(f"Slide ID not found in {PROMPTS_YAML}: {args.id}", file=sys.stderr)
            return 2
    else:
        targets = [s for s in slides if s.get("anchors")]

    existing: dict[str, Any] = {}
    if ANCHORS_JSON.exists():
        existing = json.loads(ANCHORS_JSON.read_text(encoding="utf-8"))

    all_errors: list[str] = []
    for slide_cfg in targets:
        sid = slide_cfg["id"]
        img_dir = RAW_DIR if args.raw else SLIDES_DIR
        img_path = img_dir / f"{sid}.png"
        if not img_path.exists():
            print(f"Image not found: {img_path}", file=sys.stderr)
            all_errors.append(f"[{sid}] missing image {img_path}")
            continue

        print(f"Locating anchors for {sid} ({img_path.relative_to(ROOT)})...")
        located, errs = locate_slide_anchors(slide_cfg, img_path, verify=args.verify)
        existing[sid] = located
        for aid, info in located.items():
            print(
                f"  - {aid:20s} -> left={info['left']:5.2f}%  top={info['top']:5.2f}%  "
                f"mode={info['mode']:13s}  match={info['matched_text']!r} ({info['confidence']})"
            )
        all_errors.extend(errs)

    ANCHORS_JSON.parent.mkdir(parents=True, exist_ok=True)
    ANCHORS_JSON.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote anchor coordinates -> {ANCHORS_JSON.relative_to(ROOT)}")

    if all_errors:
        print("\nAnchor verification failures:", file=sys.stderr)
        for err in all_errors:
            print(f"  FAIL: {err}", file=sys.stderr)
        return 1 if args.verify else 0

    if args.verify:
        print("All PaddleOCR anchor geometric checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
