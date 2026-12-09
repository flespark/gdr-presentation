#!/usr/bin/env python3
"""End-to-end slide diagram pipeline: Gemini API (Nano Banana) -> Watermark -> OCR Gate.

Dependencies are managed via `pyproject.toml` + `uv` (`uv sync`, or
`uv sync --extra ocr` to enable `--ocr` and `--retype-fonts`).

Examples:
  export GEMINI_API_KEY="your-api-key"

  # Generate & post-process all slides defined in assets/slide-prompts.yaml at 2K
  uv run scripts/generate_slide.py --all

  # Regenerate a single slide at 2K with optional true-font retyping & OCR gate
  uv run scripts/generate_slide.py --id backtrace-fail-closed --retype-fonts --ocr
"""

from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path
from typing import Any

import yaml
from google import genai
from google.genai import types
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from postprocess_slide import (  # noqa: E402
    DEFAULT_OUT_DIR,
    DEFAULT_RAW_DIR,
    DEFAULT_WATERMARK,
    process_slide,
    run_ocr_check,
)

DEFAULT_SPEC = REPO_ROOT / "assets" / "slide-prompts.yaml"
DEFAULT_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-nano-banana-3")


def extract_image_bytes(response: Any) -> bytes:
    """Extract raw PNG/JPEG bytes from a google-genai generate_content response."""
    parts = getattr(response, "parts", None)
    if not parts and getattr(response, "candidates", None):
        parts = response.candidates[0].content.parts
    for part in parts or []:
        inline = getattr(part, "inline_data", None)
        if inline and getattr(inline, "data", None):
            return bytes(inline.data)
    raise RuntimeError(
        "No image data returned by Gemini API. "
        f"Text response: {getattr(response, 'text', None)!r}"
    )


def generate_raw_image(
    client: genai.Client,
    model: str,
    prompt: str,
    raw_path: Path,
    edit_image: Path | None = None,
    aspect_ratio: str = "16:9",
    image_size: str = "2K",
) -> Path:
    """Call Gemini image model and save the raw no-watermark image."""
    contents: Any = [prompt, Image.open(edit_image)] if edit_image else prompt
    image_cfg_kwargs: dict[str, Any] = {"aspect_ratio": aspect_ratio}
    if image_size:
        image_cfg_kwargs["image_size"] = image_size
    config = types.GenerateContentConfig(
        response_modalities=["IMAGE"],
        image_config=types.ImageConfig(**image_cfg_kwargs),
    )
    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )
    img_bytes = extract_image_bytes(response)
    img = Image.open(io.BytesIO(img_bytes))
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(raw_path, format="PNG")
    return raw_path


def run_slide_job(
    client: genai.Client,
    model: str,
    slug: str,
    prompt: str,
    require: list[str],
    forbid: list[str],
    edit_image: Path | None,
    enable_ocr: bool,
    retries: int,
    watermark_path: Path,
    image_size: str = "2K",
    retype_fonts: bool = False,
    font_path: Path | None = None,
) -> bool:
    """Execute generate -> postprocess (watermark / optional font retype) -> optional OCR check."""
    raw_path = DEFAULT_RAW_DIR / f"{slug}.png"
    out_path = DEFAULT_OUT_DIR / f"{slug}.png"

    attempts = max(1, retries + 1)
    for attempt in range(1, attempts + 1):
        print(f"[{slug}] Generating via {model} @ {image_size} (attempt {attempt}/{attempts})...")
        generate_raw_image(
            client=client,
            model=model,
            prompt=prompt,
            raw_path=raw_path,
            edit_image=edit_image,
            image_size=image_size,
        )
        print(f"[{slug}] Raw no-watermark slide saved -> {raw_path}")

        process_slide(
            raw_path,
            out_path,
            watermark_path=watermark_path,
            retype_fonts=retype_fonts,
            font_path=font_path,
        )
        print(f"[{slug}] Watermarked 1920x1080 slide saved -> {out_path}")

        if not enable_ocr or (not require and not forbid):
            return True

        if run_ocr_check(out_path, required=require, forbidden=forbid):
            return True

        if attempt < attempts:
            print(f"[{slug}] OCR gate failed; retrying...", file=sys.stderr)

    return False


def load_spec(spec_path: Path) -> tuple[str, dict[str, dict[str, Any]]]:
    """Load global style prefix and per-slide definitions from YAML."""
    data = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
    style_prefix = str(data.get("style_prefix", "")).strip()
    slides: dict[str, dict[str, Any]] = {}
    for item in data.get("slides", []):
        slides[str(item["id"])] = item
    return style_prefix, slides


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate Banana slide diagrams, apply uniform GDR watermark, and optionally retype fonts / run OCR gate."
    )
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC, help="YAML prompt manifest path")
    parser.add_argument("--id", action="append", default=[], help="Slide ID(s) from spec YAML to generate")
    parser.add_argument("--all", action="store_true", help="Generate all slides listed in spec YAML")
    parser.add_argument("--name", type=str, help="Ad-hoc slide slug (outputs <name>.png)")
    parser.add_argument("--prompt", type=str, help="Ad-hoc prompt text (used with --name)")
    parser.add_argument("--edit", type=Path, help="Optional reference image path for targeted editing")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help=f"Gemini image model ID (default: {DEFAULT_MODEL})")
    parser.add_argument(
        "--image-size",
        type=str,
        default="2K",
        choices=["1K", "2K", "4K"],
        help="Native generation resolution before downsampling to 1920x1080 (default: 2K)",
    )
    parser.add_argument("--watermark", type=Path, default=DEFAULT_WATERMARK, help="GDR icon watermark path")
    parser.add_argument(
        "--retype-fonts",
        action="store_true",
        help="Optional: use PaddleOCR + local system font to re-render crisp text",
    )
    parser.add_argument("--font", type=Path, help="Custom TTF/TTC font path for --retype-fonts")
    parser.add_argument("--ocr", action="store_true", help="Run PaddleOCR required/forbidden token check")
    parser.add_argument("--retries", type=int, default=0, help="Retry count if OCR gate fails")
    parser.add_argument("--require", action="append", default=[], help="Ad-hoc required OCR token")
    parser.add_argument("--forbid", action="append", default=[], help="Ad-hoc forbidden OCR token")
    args = parser.parse_args()

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        print(
            "[error] Missing GEMINI_API_KEY (or GOOGLE_API_KEY) environment variable.\n"
            "Set it first: export GEMINI_API_KEY=\"...\"",
            file=sys.stderr,
        )
        return 2

    if not args.watermark.exists():
        print(f"[error] Watermark icon not found: {args.watermark}", file=sys.stderr)
        return 1

    client = genai.Client()
    jobs: list[tuple[str, str, list[str], list[str], Path | None]] = []

    if args.name:
        if not args.prompt:
            print("[error] --prompt is required when using --name.", file=sys.stderr)
            return 2
        style_prefix = ""
        if args.spec.exists() and not args.edit:
            style_prefix, _ = load_spec(args.spec)
        full_prompt = f"{style_prefix}\n\n{args.prompt}".strip() if style_prefix else args.prompt
        jobs.append((args.name, full_prompt, args.require, args.forbid, args.edit))
    else:
        if not args.spec.exists():
            print(f"[error] Spec YAML not found: {args.spec}", file=sys.stderr)
            return 1
        style_prefix, slides = load_spec(args.spec)
        selected_ids = list(slides.keys()) if args.all else args.id
        if not selected_ids:
            parser.print_help()
            return 2
        for sid in selected_ids:
            if sid not in slides:
                print(f"[error] Slide ID not found in {args.spec}: {sid}", file=sys.stderr)
                return 1
            entry = slides[sid]
            body = str(entry["prompt"]).strip()
            full_prompt = f"{style_prefix}\n\n{body}".strip() if style_prefix else body
            jobs.append(
                (
                    sid,
                    full_prompt,
                    list(entry.get("require", [])),
                    list(entry.get("forbid", [])),
                    args.edit,
                )
            )

    all_ok = True
    for slug, prompt, req, forb, edit_img in jobs:
        ok = run_slide_job(
            client=client,
            model=args.model,
            slug=slug,
            prompt=prompt,
            require=req,
            forbid=forb,
            edit_image=edit_img,
            enable_ocr=args.ocr,
            retries=args.retries,
            watermark_path=args.watermark,
            image_size=args.image_size,
            retype_fonts=args.retype_fonts,
            font_path=args.font,
        )
        if not ok:
            all_ok = False

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
