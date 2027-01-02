#!/usr/bin/env python3
"""Make a restrained, tileable slate detail map from the credited Triund photo.

Run with uv run --no-project --with pillow --with numpy python assets/references/triund/build_photo_detail.py
The output is an adaptation of the photograph, licensed CC BY-SA 2.0.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
source = Image.open(HERE / "trail_8680894554.jpg").convert("L")
# A small exposed rock patch, away from the hikers. Image coordinates are pixels.
patch = source.crop((2450, 2160, 2706, 2416))
pixels = np.asarray(patch, dtype=np.float32)
low = np.asarray(patch.filter(ImageFilter.GaussianBlur(12)), dtype=np.float32)
detail = np.clip(128 + (pixels - low) * 1.4, 64, 192).astype(np.uint8)
# Mirroring makes opposite boundaries continuous.
tile = np.concatenate((detail, detail[:, ::-1]), axis=1)
tile = np.concatenate((tile, tile[::-1, :]), axis=0)
Image.fromarray(tile).save(HERE / "triund_slate_photo_detail.png")
