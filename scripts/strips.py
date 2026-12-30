#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow>=10", "pillow-heif>=0.18"]  # heif: pictures from an iPhone
# ///
"""Cuts the photo of an old page into large, overlapping strips, so that the handwriting can be read.

  uv run strips.py PAGE.jpg [--rows 6] [--halves] [--turn 90]
  uv run strips.py PHOTO.jpg --small     instead: a small copy for the family page, without hidden data (place, time, camera)

--halves cuts an open book into its left and right page first. --turn rotates the picture clockwise.
The strips go into a folder next to the picture. The picture itself is not changed.
"""
import argparse
import re
from pathlib import Path


def boxes(width, height, rows, halves):
    """(name, box) for every strip. Strips overlap by a quarter, so that no line is cut in both."""
    step, over = height / rows, height / rows / 4
    sides = [("left", 0, round(width * .53)), ("right", round(width * .47), width)] if halves else [("page", 0, width)]
    return [(f"{side}-{r + 1:02d}", (x0, max(0, round(r * step - over)), x1, min(height, round((r + 1) * step + over))))
            for side, x0, x1 in sides for r in range(rows)]


def upright(path):
    from PIL import Image, ImageOps
    from pillow_heif import register_heif_opener
    register_heif_opener()
    image = ImageOps.exif_transpose(Image.open(path))
    if image.mode[0] in "IF":  # scans with 16 bits: otherwise everything turns white
        low, high = image.convert("F").getextrema()
        scale = 255 / ((high - low) or 1)
        image = image.convert("F").point(lambda v: v * scale - low * scale).convert("L")
    return image


def main():
    from PIL import Image, ImageOps
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("page", type=Path)
    ask.add_argument("--rows", type=int, default=6)
    ask.add_argument("--halves", action="store_true")
    ask.add_argument("--turn", type=int, default=0, choices=(0, 90, 180, 270))
    ask.add_argument("--small", action="store_true")
    a = ask.parse_args()
    if a.rows < 1:
        ask.error("--rows must be 1 or more")
    if a.small:
        image = upright(a.page)
        colours = image.info.get("icc_profile")
        image = image.convert("RGB")
        image.info = {}
        image.thumbnail((1600, 1600))
        out = a.page.with_name(a.page.stem + " small.jpg")
        image.save(out, quality=85, icc_profile=colours)
        return print("Made", out)
    image = upright(a.page).convert("L").rotate(-a.turn, expand=True)
    image = ImageOps.autocontrast(image, cutoff=1)  # once for the whole page: strip by strip, faint ink would look like strong ink
    out = a.page.with_name(a.page.stem + " strips")
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):  # strips of an earlier try with other --rows would mix with the new ones
        if re.fullmatch(r"(page|left|right)-\d+\.png", old.name):
            old.unlink()
    for name, box in boxes(*image.size, a.rows, a.halves):
        strip = image.crop(box)
        zoom = min(1900 / strip.width, 3)
        strip.resize((round(strip.width * zoom), round(strip.height * zoom)), Image.LANCZOS).save(out / f"{name}.png")
    print(f"{len(list(out.glob('*.png')))} strips in {out}")


if __name__ == "__main__":
    main()
