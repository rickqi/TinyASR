#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Generate the TinyASR Android adaptive launcher foreground (minSdk 26)."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "src", "main", "res")
WHITE = (255, 255, 255, 255)

def draw_bars(img, box_center, box_size, fill=WHITE, ss=4):
    """Draw the 7-bar waveform inside a square of side box_size centered at box_center."""
    big = img.resize((img.width * ss, img.height * ss), Image.LANCZOS) if ss > 1 else img
    d = ImageDraw.Draw(big)
    cx, cy = box_center[0] * ss, box_center[1] * ss
    S = box_size * ss
    widths = [0.085, 0.085, 0.085, 0.085, 0.085, 0.085, 0.085]
    heights = [0.34, 0.62, 0.92, 1.0, 0.72, 0.48, 0.28]
    gap = 0.075
    total = sum(widths) + gap * (len(widths) - 1)
    x = cx - total * S / 2
    for w, h in zip(widths, heights):
        bw = w * S
        bh = h * S * 0.82
        r = bw / 2
        d.rounded_rectangle([x, cy - bh / 2, x + bw, cy + bh / 2], radius=r, fill=fill)
        x += bw + gap * S
    if ss > 1:
        big = big.resize((img.width, img.height), Image.LANCZOS)
    return big

def adaptive_foreground(size=432):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # safe zone is the central 66/108 of the canvas; keep the waveform inside it
    img = draw_bars(img, (size / 2, size / 2), size * 0.62, WHITE)
    return img

def main():
    os.makedirs(os.path.join(RES, "drawable-xxxhdpi"), exist_ok=True)
    adaptive_foreground().save(os.path.join(RES, "drawable-xxxhdpi", "ic_launcher_foreground.png"))
    print("adaptive launcher foreground written")

if __name__ == "__main__":
    main()
