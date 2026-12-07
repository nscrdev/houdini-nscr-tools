"""Build nscr_gradients ramp data from images.

Usage: python nscr_gradients_extract.py items.json out_dir
items.json: [{"id":..., "name":..., "filePath":...}, ...]  (Eagle items)

For each image: k-means in Lab on a downsampled copy, drop tiny clusters,
order the swatches dark to light, and write ramp points in scene-linear RGB.
Writes out_dir/gradients.json and out_dir/contact_sheet.png.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

K = 8
MIN_SHARE = 0.025
SEED = 7


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lin_to_lab(rgb):
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = rgb @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def kmeans(x, k, iters=30):
    rng = np.random.default_rng(SEED)
    c = x[rng.choice(len(x), 1)]
    for _ in range(1, k):  # k-means++ init
        d = ((x[:, None] - c[None]) ** 2).sum(-1).min(1)
        c = np.vstack([c, x[rng.choice(len(x), p=d / d.sum())]])
    for _ in range(iters):
        lab = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([x[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(k)])
    return c, lab


def palette(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((160, 160))
    srgb = np.asarray(im, dtype=np.float64).reshape(-1, 3) / 255.0
    lin = srgb_to_lin(srgb)
    lab = lin_to_lab(lin)
    _, idx = kmeans(lab, K)
    swatches = []
    for i in range(K):
        sel = idx == i
        share = sel.mean()
        if share < MIN_SHARE:
            continue
        swatches.append((lab[sel, 0].mean(), lin[sel].mean(0), share))
    swatches.sort(key=lambda s: s[0])
    n = len(swatches)
    return [{"pos": i / (n - 1) if n > 1 else 0.0,
             "value": [round(float(v), 5) for v in s[1]],
             "interp": "linear"} for i, s in enumerate(swatches)]


def clean_label(name):
    name = re.sub(r"\(\d+\)", "", name)
    name = re.sub(r"\b(Behance|Pinterest|Photo by.*|May be art.*)\b", "", name, flags=re.I)
    name = re.sub(r"[^\w\s\-]", " ", name, flags=re.ASCII)
    name = re.sub(r"\s+", " ", name).strip()
    return name or "Gradient"


def ramp_strip(points, w, h):
    t = np.linspace(0, 1, w)
    pos = np.array([p["pos"] for p in points])
    val = np.array([p["value"] for p in points])
    row = np.stack([np.interp(t, pos, val[:, c]) for c in range(3)], 1)
    row = (lin_to_srgb(row) * 255).astype(np.uint8)
    return Image.fromarray(np.repeat(row[None], h, 0))


def main(items_path, out_dir):
    items = json.loads(Path(items_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    counts, results = {}, []
    for it in items:
        base = clean_label(it["name"])
        counts[base] = counts.get(base, 0) + 1
        results.append((it, base))
    seen = {}
    gradients = []
    for it, base in results:
        if counts[base] > 1:
            seen[base] = seen.get(base, 0) + 1
            label = f"{base} {seen[base]:02d}"
        else:
            label = base
        slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
        gradients.append({"name": f"nscr::recipe::ramp_rgb::{slug}", "label": label,
                          "eagle_id": it["id"], "source": it["filePath"],
                          "points": palette(it["filePath"])})
        print(label, len(gradients[-1]["points"]))
    (out / "gradients.json").write_text(json.dumps(gradients, indent=1, ensure_ascii=False), encoding="utf-8")

    tw, th, sw = 120, 90, 360
    sheet = Image.new("RGB", (tw + sw + 20, len(gradients) * (th + 6) + 6), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, g in enumerate(gradients):
        y = 6 + i * (th + 6)
        im = Image.open(g["source"]).convert("RGB")
        im.thumbnail((tw, th))
        sheet.paste(im, (6, y))
        sheet.paste(ramp_strip(g["points"], sw, th - 22), (tw + 12, y))
        d.text((tw + 12, y + th - 18), g["label"], fill=(220, 220, 220))
    sheet.save(out / "contact_sheet.png")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
