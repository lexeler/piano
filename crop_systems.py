"""Crop each page into individual systems (lines of music) for careful reading."""
from PIL import Image
import os, json

SRC = "/home/lexeler/piano/pages"
DST = "/home/lexeler/piano/systems"
os.makedirs(DST, exist_ok=True)

# Approximate y-coordinates of system boundaries per page (pixels at 300dpi).
# We'll detect them automatically by finding rows of mostly-white space.
import numpy as np

def find_systems(img_path, min_gap_px=40, threshold=240):
    im = Image.open(img_path).convert("L")
    arr = np.array(im)
    H, W = arr.shape
    # Row darkness: count of dark pixels per row
    dark = (arr < threshold).sum(axis=1)
    # Smooth
    win = 5
    kernel = np.ones(win) / win
    dark_s = np.convolve(dark, kernel, mode="same")
    # Threshold for "row contains musical content": at least 1% width has dark pixels
    is_content = dark_s > (W * 0.01)
    # Find runs of content separated by gaps
    systems = []
    in_sys = False
    start = 0
    gap_count = 0
    for y in range(H):
        if is_content[y]:
            if not in_sys:
                start = y
                in_sys = True
            gap_count = 0
        else:
            if in_sys:
                gap_count += 1
                if gap_count >= min_gap_px:
                    end = y - gap_count
                    if end - start > 50:  # minimum system height
                        systems.append((start, end))
                    in_sys = False
                    gap_count = 0
    if in_sys:
        systems.append((start, H - 1))
    return systems, (W, H)

manifest = {}
for i in range(1, 8):
    p = f"{SRC}/p-{i}.png"
    sysies, (W, H) = find_systems(p)
    print(f"page {i}: {len(sysies)} systems, size {W}x{H}")
    im = Image.open(p)
    page_systems = []
    for j, (y1, y2) in enumerate(sysies, 1):
        # add small padding
        pad = 15
        y1p = max(0, y1 - pad)
        y2p = min(H, y2 + pad)
        crop = im.crop((0, y1p, W, y2p))
        out = f"{DST}/p{i}_s{j:02d}.png"
        crop.save(out, optimize=True)
        page_systems.append({"file": out, "y1": y1p, "y2": y2p})
    manifest[f"p{i}"] = page_systems

with open(f"{DST}/manifest.json", "w") as f:
    json.dump(manifest, f, indent=2)
print("done")
